# STATISFY Sheet Manager — contratto API (v1)

Fonte unica per backend (`backend/`, FastAPI) e frontend (`frontend/`, React + Vite + TS).
Le regole (formule, creazione, level up, combattimento, morte) vivono **solo nel backend**: il frontend mostra ciò che riceve.
Riferimento funzionale: il mockup in `mockup/` (`rules.js`, `data.js`, `screens/*.js`). Il comportamento va replicato.

- Base URL: `/api` (in sviluppo Vite fa da proxy verso `http://127.0.0.1:8000`).
- JSON ovunque; numeri come numeri, nessuna formattazione lato server.
- Auth: `Authorization: Bearer <token>` (JWT HS256, scadenza 12h). Ruoli: `master`, `player`.
- Errori: status HTTP + `{"detail": "messaggio in italiano leggibile dall'utente"}`. Validazione 422 con `detail` stringa (non la lista Pydantic grezza).
- Permessi: il `player` vede e modifica solo i PG con `owner_id` = proprio id; il `master` tutto. Tutte le rotte `/campaign`, `/npcs`, `/issues` e `/forge` sono solo master (403 altrimenti).
- Limiti e conflitti (tutti con `detail` in italiano):
  - **413** corpo oltre 1 MB (JSON) o 6 MB (multipart).
  - **422** numeri non finiti nel JSON (`NaN`, `Infinity`, `1e999`) e interi oltre i 64 bit (anche negli id del percorso).
    Tetti: `amount` delle azioni di combattimento ≤ 10⁹, `valore` di uno status entro ±10⁹, `level` ≤ 9999,
    `quantita` di un oggetto ≤ 10⁹.
  - **409** blocco ottimistico: se due sessioni salvano lo stesso PG (o la stessa voce della Forgia) nello stesso istante,
    la seconda riceve 409 «modificato da un'altra sessione» e deve ricaricare. Vale anche per vincoli violati in
    contemporanea (es. due PG con lo stesso nome).
  - **429** su `POST /api/auth/login` dopo 10 tentativi falliti in 10 minuti per stesso utente e IP (50 per IP),
    con header `Retry-After`. Un login riuscito azzera il conteggio. Utente inesistente e password errata danno
    la stessa risposta nello stesso tempo.

## Utenti di sviluppo (seed)
| username | password | ruolo | display_name |
|---|---|---|---|
| master | master | master | Il Narratore |
| giocatore1 | giocatore1 | player | Giocatore 1 |
| giocatore2..6 | uguale allo username | player | Giocatore 2..6 |

Sono credenziali di sviluppo, create solo dal seed; vanno anche nel README.

## Auth
- `POST /api/auth/login` `{username, password}` → `{token, user}`
- `GET /api/auth/me` → `User`

`User = {id: int, username: str, display_name: str, role: "master"|"player"}`

## Regole
- `GET /api/rules` → configurazione statica per la UI:
```json
{
  "creation": {"base": 10, "bonus_points": 20, "min": 1, "name_min": 3, "name_max": 15},
  "level": {"auto_per_level": 1, "free_per_level": 10, "talent_levels": [{"livello": 5, "rarita_id": 817, "rarita": "Comune"}, …]},
  "sources": [{"key": "iniziale", "label": "Iniziale", "help": "..."}, "... creazione, investiti, levelup, altro, titoli, oggetti"],
  "grades": ["Assoluto Novizio", "...", "Maestro"],
  "rarities": [{"name": "Comune", "key": "comune", "grade": 1, "weapon_base": [15, 30], "creature_mult": 1}, "..."],
  "positions": ["Mischia", "Media distanza", "Lunga distanza", "Elevato", "Coperto"],
  "power_ranks": [{"min": 1, "name": "Soldato Semplice"}, "..."],
  "slots": [{"key": "testa", "label": "Testa", "side": "left"}, "... 16 slot (left/right/bottom)"]
}
```
Le classi non sono più qui (passo 11): quelle che si scelgono alla creazione sono `GET /api/classi/creazione`.

Slot (16, vocabolario chiuso: D6, D9): `testa, collo, spalle, mantello, torso, polsi, mani, cintura, gambe, piedi, anello1,
anello2, ninnolo1, ninnolo2, manoPrincipale, manoSecondaria`. Quali slot occupa un oggetto lo dice la sua definizione nel
catalogo (`slot`: alternative di insiemi di slot, revisione 0049); i tipi di equipaggiamento di prima non ci sono più.

- `POST /api/rules/preview` (autenticata; `stats` ≤ 100 righe) `{stats: [StatRow...], magia?: {nucleo}, classe_id?}` → `{totals: {CODE: number},
  derived: [Derived...]}`. Serve all'anteprima live (creazione, level up). Nessuna persistenza. `magia.nucleo` = il grado
  del nucleo magico com'è sulla scheda (D398); i numeri del divisore sono le regole. Revisione 0049: `inventory`,
  `item_bonus` ed `equip` non ci sono più → 422 (D118). **D486:** `classe_id` (una classe che si sceglie alla creazione; altrimenti 422) calcola il PG che nascerebbe con quella classe, con ciò che concede e la dotazione indossata (D485): gli stessi numeri del PG creato. Senza, la scheda nuda.
  **D504:** `pg_id` (un PG di chi chiede; il Master: ognuno; altrimenti 404) calcola sulla scheda intera del PG (oggetti,
  status, titoli: tutto ciò che lo modifica) con i soli punti `investiti` delle righe mandate, per codice: è l'anteprima
  del level up.

## Tipi

```ts
StatRow = { code: string; name: string; kind: "base"|"avanzata"; iniziale: number; creazione: number;
            investiti: number; levelup: number; altro: number;
            titoli: number;      // passo 9 (D21): bonus fissi dei titoli del catalogo posseduti, calcolato dal server
            oggetti: number;     // pacchetto B (D164): bonus fissi che gli oggetti del PG danno (righe «Statistiche
                                 // che dà» e passive concesse, nello stato in cui valgono), calcolato in lettura
            note?: string|null; total: number }  // total calcolato dal server (somma di tutte le colonne)

// Le derivate delle statistiche avanzate compaiono solo se il PG ha quella statistica:
// la Fortuna (statistica con il flag `fortuna` nel catalogo, oggi LCK) → bonusFortuna.
// Massimi e rigenerazioni delle risorse vengono dai dati delle risorse che il PG possiede (passo 4), con le chiavi di
// sempre: hp, mp, sp (i massimi), regen (Regen HP) e, per chi possiede il KI, ki ("KI max" = 100 + KI×8), kiCombat,
// kiFuori, kiMeditazione. Una risorsa nuova del catalogo aggiunge la sua derivata (chiave = codice minuscolo).
Derived = { key: string; label: string; fmt: "int"|"int1"|"kg"|"pct"|"permin"|"mult"|"dec";
            base: number;        // valore formula (già limitato da cap)
            bonus: number;       // sempre 0 (pacchetto B): ciò che un oggetto dà è un modificatore come gli altri.
                                 // D171: Difesa = VIT/10 + armatura × (1 + VIT/100), Difesa magica lo stesso con
                                 // INT, Blocco = scudo + STR/40 se scudo > 0: armature e scudi danno il parametro
                                 // (`armatura`, `scudo`) con una passiva concessa (`somma` sul parametro)
            value: number;       // base + bonus, limitato da cap
            formula: string;     // es. "1 + INT/60" (già risolta per il PG)
            explain: string;     // es. "1 + 86/60"
            src: string; note?: string|null; cap?: number|null; disputed: boolean;
            // D69, solo critico e blocco: `cap` è il tetto che vale adesso per il PG; `tetto` dice se ha tagliato e chi lo ha cambiato.
            // D116: `id`/`nome` = la fonte che concede l'abilità (se c'è), `passiva` = chi porta la riga, `origine` = abilita|status…;
            // uno status nascosto: tutto null e `nascosto: true`
            tetto?: { predefinito: number; valore: number; tagliato: boolean; prima: number;
                      cambiato_da: { id: number|null; nome: string|null; passiva: string|null; origine: string;
                                     nascosto?: true }[] };
            // D113 §5: i termini della formula che leggono una statistica (Evasione = "DEX / 20 + LCK / 20 %").
            // contributo = valore × molt × fattore / divisore. `esiti` senza nomi: i nomi stanno in `modificatori`
            contributi?: { statistica_id: number|null; codice: string; valore: number; molt: number;
                           divisore_formula: number; fattore: number; divisore: number; contributo: number;
                           esiti: { fattore?: EsitoContributo; divisore?: EsitoContributo } }[] }
EsitoContributo = { base: number; valore: number;
                    applicati: {effetto: string; effetto_tipo: "permanente"|"in_corso"; motivo?: string}[]; scartati: [...] }
StatisticaFonte = { id; statistica_id; nome; codice; valore: number; vincolata: bool; testo: string }  // D113 §3

Character = {
  id: int; owner_id: int; owner_name: string;
  name: string; classe: string; level: int; exp_pct: number; pvp: "Bianco"|"Grigio"|"Rosso";
  regno_di_partenza: RegnoBreve|null; cittadinanza: RegnoBreve|null;  // D291, D298 (revisione 0067): regni per id
  gilda: {nome: string; ruolo: string};
  profile: {eta; sesso; patria; alleanze; capelli; occhi; abbigliamento; segni; statura};  // solo testo, max 2000 caratteri
  stats: StatRow[]; magia: {nucleo: int};   // revisione 0049: niente corone, scellini, item_bonus, equip
                                 // D398 (revisione 0098): nucleo = il grado della skill con il flag `nucleo_magico`, in lettura
  resources: {hp: number; mp: number; sp: number; [codice: string]: number};  // valore attuale di ogni risorsa posseduta;
                                 // la chiave è il codice minuscolo ("ki" solo per chi possiede il KI)
  risorse: {id: int; code: string; codice: string; name: string; colore: string; di_sistema: bool;
            value: number; max: number; aspetto: "barra"|"tacche"; turno: number|null}[];
                                 // le stesse risorse come le descrive il catalogo, nell'ordine in cui si mostrano: `id` serve
                                 // per «spendi» e «ripristina», `name` e `colore` (valore CSS) per la barra, `aspetto` = come
                                 // si mostra (barra o contatore a tacche), `turno` = quanto cambia a fine turno di scontro
                                 // (null = in combattimento non si rigenera; negativo = si disperde).
                                 // I valori delle risorse sono ESATTI, con i decimali (D38): la rigenerazione si calcola sul
                                 // tempo trascorso. Si arrotondano all'intero solo quando si mostrano.
  titoli:   {id: int; titolo_id: int; nome; descrizione; rarita: string|null; rarita_nome; unico: bool; archiviato: bool;
             acquisito_at; statistiche: StatisticaFonte[]; concessioni: Concessione[]}[];  // passo 9: i titoli del catalogo posseduti
  talenti:  {id: int; talento_id: int; nome; descrizione; rarita: string|null; rarita_nome; archiviato: bool;
             acquisito_at; statistiche: StatisticaFonte[]; concessioni: Concessione[]}[];  // passo 10: i talenti del catalogo posseduti;
                                                                              // `rarita` è quella a cui il PG lo possiede
  oggetti: IstanzaOggetto[];   // D163, revisione 0049: le copie degli oggetti del catalogo che porta (sola lettura)
  famigli:  Famigli;           // D344, D350, revisione 0074: i pet legati e il controllo (vedi «Famigli» in fondo)
  maledizioni: StatusAddosso & {effetti: string[]; concede: string[]}[];  // D341, revisione 0073: gli status del ramo «Maledizione» addosso (le nascoste solo al Master, D53)
  reputation: {scope; target; value: number; range: number; label}[];
  combat: { position: string; turn: int; effects: {name; kind: "good"|"bad"; text; turns: int; hpPerTurn?: number; absorb?: number}[];
            cooldowns: {name; turns: int}[]; log: string[]; log_at?: string[] };   // log: ultime 20 righe, più recente per ultima
            // log_at: ora ISO (UTC) di ogni riga di log, parallelo dalla fine; "" per le righe scritte prima che esistesse.
            // Serve alla plancia per unire tiri e combattimento in un solo registro ordinato.
  death?: { lost: number; malus: string; bonus: string; protected: boolean } | null;  // ultimo esito, se appena morto
  // calcolati dal server a ogni risposta:
  derived: Derived[]; totals: {[code: string]: number};
  free_points: {total: int; used: int; left: int};   // total = (level-1)*10, used = somma investiti
  power_rank: string; next_talent_level: int | null;  // D570: null dopo l'ultimo livello della scala
}
IstanzaOggetto = { id: int; oggetto_id: int; nome; descrizione;   // nome e dati letti adesso dalla definizione (D1)
                   quantita: int; durabilita: int|null; durabilita_max: int|null;   // durabilita = massima meno l'usura della copia, 0 se è rotta (D716)
                   alternativa: int|null;     // l'alternativa di slot in cui è indossata; null = nella borsa
                   indossata: string[];       // gli slot che occupa adesso ([] = nella borsa)
                   impilabile: bool; peso: number|null; valore: number|null;   // valore in corone: contratto (D161)
                   categorie: int[]; archiviato: bool }
RegnoBreve = { id: int; nome: string; archiviato: bool }
CharacterSummary = { id; owner_id; owner_name; name; classe; level; exp_pct; regno_di_partenza; cittadinanza; pvp; gilda; power_rank;
                     hp: number; hp_max: number }
```

## Personaggi
- `GET /api/characters` → `CharacterSummary[]` (player: solo i propri)
- `GET /api/characters/{id}` → `Character`. Passo 6b: `status` = gli status che il PG ha addosso, dentro e fuori dagli
  scontri: `[{id, status_id, nome, descrizione, polarita, durata_s, turni, stack, valore, chiave, tipo_danno,
  origine_voce_id, applicata_at}]`. `durata_s` = secondi rimanenti (`null` = perenne); `turni` = la stessa durata in turni
  di scontro (secondi / 6 per eccesso, 0 = perenne). `chiave` = a cosa si riferisce, come si mostra (la statistica
  modificata, o il nome del tipo di danno: «Ignis»); `tipo_danno` = lo stesso tipo di danno come riferimento del
  catalogo (D41: `fisico`, `magico`, `puro` oppure `voce:<id>`), `null` se lo status non riguarda un tipo di danno. Solo il Master li cambia (vedi «Status addosso ai portatori»).
  Passo 6c-3 (D55): ogni status ha anche la sua origine, `veicolo` (`mano` | `abilita` | `sistema` | `null` = non
  registrato), `origine_abilita`, `usata_da_pg_id` e `usata_da` (il nome di quel PG).
  Passo 7b: `abilita` = le abilità del catalogo che il PG conosce, `[AbilitaConosciuta]` (vedi «Abilità dei
  personaggi»).
  **D107**: i dati scritti sulla scheda prima del catalogo non esistono più. `Character` non ha `titles`, `skills`,
  `active_skills`, `talents`, `classe_vecchia`; `profile` non ha `razza`; `Npc` non ha `race_vecchia`. Titoli, talenti,
  abilità, classi e razza sono solo quelli del catalogo (`titoli`, `talenti`, `abilita`, `classi`, `razza`): finché il
  Master non li assegna, la scheda resta senza.
- `POST /api/characters` — creazione guidata → `Character` (201). D573: il suo presente nasce all'ora del mondo, o alla frontiera se è più avanti. D485: la dotazione della classe (gli oggetti che concede non vincolati) nasce indossata, ognuna nella prima alternativa di slot libera; il resto in borsa.
  `{name, classe_id, stats: {STR, DEX, VIT, INT}, regno_id}` — valori finali (base 10 ± punti). `regno_id` = l'id di un
  regno non archiviato (`GET /api/regni/partenza`, D291): diventa il regno di partenza e la prima cittadinanza. D489:
  il regno è aperto o consigliato; un regno chiuso è un 422 con il motivo del Master («Non si può partire da
  Frostland, chiuso dal Master: solo ghiaccio.»), uno nascosto lo stesso 422 di un regno che non c'è («Regno
  inesistente.»). Vale anche per il Master, che apre il regno o cambia il regno del PG dopo. `classe_id` = l'id di una
  classe del catalogo con `scelta_creazione` vero (passo 11; D83: una proprietà della classe, non un flag). Il PG nasce con quella classe in `classi` (livello 1),
  il suo `equip_iniziale` e ciò che la classe concede in dotazione.
  Passo 11, in `Character` e nel riepilogo: `classe` = il nome della classe attuale letto dal catalogo ("" se non ne ha);
  in `Character` anche `classi: ClassePosseduta[]` e
  `razza: {id, nome, descrizione, archiviata, statistiche, concessioni} | null` (`statistiche`: D113 §3).
  Validazioni (422 con messaggio): nome 3–15 solo lettere/numeri, unico (case-insensitive); ogni stat ≥ 1;
  somma(valore−10) == 20 esatti; classe e regno esistenti. Il PG nasce lv 1, exp 0, PvP Bianco,
  risorse al massimo, con gli oggetti che la classe concede (D170, revisione 0050: l'equipaggiamento iniziale è una
  concessione di oggetti, consegnata nella borsa; il denaro è un oggetto che il Master dà, D161), posizione "Mischia". owner = utente corrente (il master può passare `owner_id` opzionale).
- `PATCH /api/characters/{id}` — modifica parziale → `Character`. Si inviano solo le sezioni da cambiare. Tutto viene
  validato prima di salvare: se un controllo fallisce (422) non cambia nulla.
  - **Liste con id** (revisione 0074): non ce ne sono più. `pets` e `rimossi` sono un 422 «non esiste più»: un
    famiglio è un esemplare legato (`/api/famigli`).
  - **Player** (solo i propri PG): `resources`, `combat.position`. Qualsiasi campo del Master → 403.
  - **Master**: anche `level` (int ≥ 1), `exp_pct` (0–100), `cittadinanza_id` e `regno_di_partenza_id` (D298: id di un
    regno non archiviato, o null; `regno` è un 422 «non esiste più»), `pvp`, `gilda`, `profile`, `stats` e le
    `curses` (revisione 0073) è un 422 «non esiste più»: una maledizione è uno status.
  - Non modificabili da nessuno: `name`, `id`, `owner_id` → 422.
  - **D107, campi tolti**: `titles`, `talents`, `skills`, `active_skills`, `classe` (anche dentro `rimossi`) e
    `profile.razza` → 422 per chiunque, Master o giocatore: «Il campo «…» non esiste più», con l'indicazione di dove si fa
    adesso. Titoli: `/api/titoli/pg/{id}`; talenti: `/api/talenti/pg/{id}`; abilità: `/api/abilita/portatori/pg/{id}`;
    devozione (D137): `/api/devozione/pg/{id}`;
    classi: `/api/classi/pg/{id}`; razza: `/api/razze/pg/{id}`.
  - **D161, D163 (revisione 0049), campi tolti**: `inventory`, `item_bonus`, `equip`, `corone`, `scellini` → 422 per
    chiunque. Gli oggetti si danno e si spostano da `/api/oggetti`; il denaro è un oggetto (Valori → Monete).
  - **D244 (revisione 0060), campo tolto**: `quests` → 422 per chiunque. Le missioni sono entità: `/api/missioni`.
  - `stats`: elenco completo delle righe `{code, name, kind, iniziale, creazione, investiti, levelup, altro, titoli, note}`.
    `code` 2–5 lettere maiuscole, unico; STR, DEX, VIT, INT restano e sono le sole `kind: "base"`; totale ≥ 0.
    `total` inviato viene ignorato (ricalcolato). Anche `titoli` e `modificatori` si ignorano (passo 9). `titoli_vecchi` non esiste più (revisione `0035`, D107): inviato → 422.
    La colonna **`oggetti`** è calcolata in lettura dagli oggetti (pacchetto B, D164), come `titoli`: inviata si
    ignora. Cambiare il livello non tocca la colonna `levelup`.
  - `resources`: `{codice minuscolo: valore}`; 0 ≤ valore ≤ massimo (calcolato sulle stat dopo la modifica), altrimenti 422.
    Ogni chiave è facoltativa: una risorsa non inviata resta quella salvata. Una chiave che non è una risorsa posseduta
    dal PG (es. `ki` per chi non ha il KI) → 422 «il personaggio non possiede questa risorsa».
    Se `stats` abbassa un massimo, le risorse correnti scendono al nuovo massimo. `magia` (D398, revisione 0098) → 422
    «non esiste più»: il nucleo magico è una skill del catalogo, con i suoi gradi.
    Il KI segue la statistica KI: se il Master la aggiunge il KI parte dal massimo; se la toglie, `resources.ki` sparisce.
  - Regole sulle liste (`rules.sheet_errors`):
    `lvl` (Grado) 1–10 e `pct` 0–100 o `"MAX"` per skill, skill attive e skill dei pet; `cd` ≥ 0; `lvl` dei pet ≥ 1;
    reputazione con `range` ≥ 0 e |`value`| ≤ `range` quando `range` > 0. `name` (e `target`
    della reputazione) obbligatorio.
  - Campi non previsti negli elementi delle liste si conservano.
- `DELETE /api/characters/{id}` — solo master → 204

### Level up
- `POST /api/characters/{id}/level-up` → `Character` — D424: un giocatore sale solo con l'EXP che basta (`exp_pct` ≥ 100,
  `GET /api/rules` → `level.exp_per_level`), altrimenti 403; il Master sempre (l'EXP torna a 0). level+1; `levelup` +1 su ogni stat (base e avanzate); i punti liberi crescono di 10 (deriva da level). Se il nuovo livello è nella scala dei talenti (D570), `combat.log` riceve "Nuovo talento disponibile…".
- `POST /api/characters/{id}/distribute` `{alloc: {CODE: int>=0}}` → `Character` — aggiunge a `investiti`; 422 se somma > `free_points.left` o codice inesistente.

### Equipaggiamento
Le rotte `/api/characters/{id}/equipment/*` non ci sono più (revisione 0049). Indossare, togliere e usare: vedi
[Oggetti, pacchetto B](#oggetti-pacchetto-b-revisione-0050); dare e spostare: [Oggetti](#oggetti-pacchetto-a-revisione-0049).

### Combattimento (ogni rotta → `Character`, con riga aggiunta a `combat.log`)
**D225:** la plancia non dà danni, cure e spese a mano: `POST …/combat/action` e `DELETE …/combat/effects/{index}` non
ci sono più (404). Un colpo è un'abilità (il gesto unico, `/api/gesto`); un numero deciso al tavolo è una rettifica del
Master (`/api/rettifiche`). Il giocatore non cambia a mano le sue risorse: `PATCH /api/characters/{id}` con
`resources` è del Master (403 per il giocatore).
Dal passo 6c-2 la plancia non ha più un elenco di «effetti» (D52): ciò che un PG ha addosso sono gli status
(`Character.status`), gli stessi di uno scontro. Nelle righe del registro il valore attuale di una risorsa è scritto per
difetto (99,6 → «99», D54); le risposte portano sempre il valore esatto.
- `POST /api/characters/{id}/combat/end-turn` — passano i secondi di un turno (6) nel contesto del turno di scontro: ogni
  risorsa posseduta che ha una regola di rigenerazione in quel contesto recupera, mai oltre il massimo (oggi MP +15% e
  SP +25% del massimo, KI +VIT/30; gli HP non hanno una regola). Il valore salvato è esatto (136,5); nel registro è
  intero. Poi `turn`+1. Le ricariche (`combat.cooldowns`: le righe di `ricarica`, D86; i promemoria
  scritti a mano di prima li ha tolti la revisione 0058) scalano di un turno perché è passato il tempo di un turno (D39). Riga nel registro: «Fine turno: MP +137, SP +840.».
  È tempo che passa (D15): gli status addosso al PG (`Character.status`) perdono 6 secondi e a zero scadono («Status
  terminati: Veleno.»), e un danno o una cura a turno scatta (D48: «Sanguinamento: −3 HP.»). Uno status nascosto al
  giocatore non viene nominato: i suoi HP compaiono senza nome («−5 HP.») e la sua fine non si scrive (D53).
- `POST /api/characters/{id}/combat/reset` — «Nuovo scontro»: turno 1, cooldown e log svuotati. Gli status non si toccano (D50).
- `POST /api/characters/{id}/death` `{hubris: bool, respawn: "checkpoint"|"here"}` — regola morte (−1,5 livelli, −3 per Hubris,
  lv 1–2 protetti); respawn checkpoint → risorse al 50% (KI incluso), here → 1 HP e MP/SP/KI invariati; cooldown azzerati.
  **Status (D50):** il PG perde gli status che ha addosso, tranne quelli con il flag `persiste_alla_morte` (proprio o
  ereditato); poi, se il livello non è protetto, riceve i due status della morte, trovati dai flag `malus_morte` e
  `bonus_morte` (seed: «Debolezza post-mortem» 1 ora, «Slancio di rinascita» 30 minuti), per la durata suggerita dalla
  loro definizione. Valorizza `death`: `{lost, protected, malus, bonus, status: [{id, nome, descrizione, polarita,
  durata_s, stack}], persi: [nome]}`. `malus` e `bonus` sono il testo di sempre («−10% a tutte le statistiche per 1 ora»),
  ricavato dai due status; `status` li elenca; `persi` sono i nomi degli status persi (non quelli nascosti al giocatore).
  I due status non cambiano ancora i numeri: arrivano con i modificatori (passo 8).
  **Morire di nuovo (D57):** chi ha già addosso il malus lo riceve un'altra volta: gli stack si sommano (fino al
  massimo della definizione, che di partenza non c'è) e la durata torna piena per tutti. `stack` dice quanti ne ha
  dopo questa morte, e `malus` lo scrive: «−10% a tutte le statistiche (×2) per 1 ora». Il bonus ha un solo stack: si
  rinnova soltanto. L'origine dei due status è `sistema`, chiunque segni la morte.
- **«Usa abilità» dalla scheda**, senza aprire uno scontro: è la forma della plancia del **gesto unico** (D224, sotto
  «Il gesto unico»). `GET /api/characters/{id}/abilita` (abilità del catalogo usabili; bersagli: `{pg: [{id, nome}],
  creature: [{id, nome, hp, max}]}`, gli esemplari al tavolo), `POST …/abilita/anteprima` e `POST …/abilita`
  `{istanza_id, nodi?, bersaglio?: {tipo: "nessuno"|"pg"|"creatura"|"voce", id? (pg; creatura = id dell'esemplare),
  nome?, difesa?, resistenza?}, tiri?}` → `{character, eventi, passi, tiri, uso}`. La creatura è un esemplare salvato
  (prima: la riga dell'incontro in corso della Forgia, con `index`: non c'è più). Il nucleo riscrive chi agisce e il
  bersaglio: status, tutte le risorse, ricariche dagli usi contati (anche le passive), scudo speso, posizione (D227).
  **Un solo elenco di status (D52):** prima del calcolo lo stato riceve gli status che chi usa e il PG bersaglio hanno
  addosso, dopo le differenze tornano sulle loro righe con le tre operazioni (applica, rimuovi, modifica). Quindi gli
  stack si sommano, lo Scudo addosso al bersaglio assorbe, chi è stordito o silenziato riceve 422 («Kelvin non può agire
  (Stordito).»), e una combinazione riconosciuta apre la richiesta `combinazione_status`. `eventi` e il registro del PG
  non nominano gli status nascosti a chi non è il Master.
  **Chi tocca gli status (D55):** è l'unico modo in cui un giocatore applica o toglie uno status, sul proprio PG o su
  un altro. Può usare solo le abilità del proprio PG (404 per il PG di un altro e per un'abilità che il suo non ha).
  Status, intensità, durata e status rimossi sono quelli della meccanica: la richiesta non ha campi per sceglierli (un
  campo in più → 422), e un valore in `tiri` fuori dall'intervallo della meccanica vale il suo estremo. Lo status
  nato così ha `veicolo: "abilita"`, il nome dell'abilità e il PG che l'ha usata.

## I presenti dei PG (`/api/presenti`, solo master; D468–D474, revisione 0108)

L'orologio resta l'ora del mondo; ogni PG ha un presente (fino a che ora ha vissuto). Le ore sono secondi
dell'orologio; `calendario` la loro data nel calendario principale. Un giocatore: 403.

- `GET /api/presenti` → `{orologio: {ora, calendario}, frontiera: {ora, calendario} | null, scarto_massimo_s,
  presenti: [{id, nome, ora, calendario, scarto, in_conta, conta, fermo, escluso_da: {id, testo} | null,
  gruppo: {id, nome} | null}], gruppi: [{id, nome, ora | null, membri: [id]}], eventi: [{id, testo, inizio, durata_s,
  partecipanti: [id]}], avvisi_eventi: [{evento: {id, testo}, inizio, avanti: [{id, nome, ora, fermo}], indietro: […],
  testo}], contatti: [contatto]}`. **La frontiera** (D470) è il presente più indietro fra chi conta (`conta`: `in_conta`
  e non escluso da un evento con partecipanti a cui non partecipa, D474); `null` se nessuno conta. `scarto` = quanto il
  PG è avanti alla frontiera. Il presente di un gruppo è quello comune dei suoi PG (`null` se divergono).
  `avvisi_eventi` (D474): un partecipante è già all'inizio dell'evento e un altro no.
- `PUT /api/presenti/{pg_id}/conta` `{in_conta: bool}` → il quadro. Toglie o rimette il PG dalla conta (D470). D569: chi rientra ed è
  indietro riparte dalla frontiera, riposando. 404; 409 se è fermo nel tempo.
- `PUT /api/presenti/{pg_id}/fermo` `{fermo: bool}` → il quadro. Vero: concede «Fermo nel tempo» (D471: chi lo porta
  non vive tempo); falso: toglie ogni status che ferma. 404; 409 se il catalogo non ha lo status del flag
  `fermo_nel_tempo`. Il fermo arriva anche da sé, oltre `tempo_scarto_massimo_giorni` (una regola; 0 = mai).
- `GET /api/presenti/contatti?tutti=false` → `[contatto]`, i più recenti prima: da decidere, o anche i decisi. Un
  contatto (D473): `{id, pg: {id, nome}, presente, altro: {id, nome}, presente_altro, scarto, entita: {tipo:
  pg|npc|creatura|oggetto|regno|luogo, id, nome}, modo: tocco|lettura, sessione, at, scelta, fascia, status_istanza_id,
  nota, decisa_at, calendario: {presente, presente_altro}}`. Nasce quando un PG agisce (il gesto, un'azione nello
  scontro) su un'entità che un altro PG ha già toccato più avanti, o su un PG con il presente più avanti. Solo un
  avviso: l'azione è già avvenuta. La risposta del gesto porta `contatti` solo al Master. **D481 (revisione 0109)**:
  nasce anche dal passaggio di mano di un possedimento (il `luogo`, e il regno che entra o esce) e da un insediamento
  (il regno), dall'oggetto passato a un altro PG, e dalle letture (`modo: lettura`: il giocatore che guarda
  `GET /api/regni/pubblici/{id}` con il suo PG); anche una lettura più avanti di un altro fa nascere un contatto.
- `POST /api/presenti/contatti/{id}/decisione` `{scelta: canone|paradosso|backlash, fascia?: chiave di una fascia del
  backlash (con backlash), nota?: string (≤ 500)}` → il contatto. `backlash`: lo status della fascia addosso a chi ha
  agito (D391), per la sua durata suggerita. 404; 422 se già deciso o la fascia non c'è.
- `GET /api/presenti/eventi/{innesco_id}/partecipanti` → `{innesco_id, pg_ids}`.
- `PUT /api/presenti/eventi/{innesco_id}/partecipanti` `{pg_ids: int[] (max 200)}` → `{innesco_id, pg_ids}` (senza
  doppioni, nell'ordine dato): chi partecipa all'evento, al posto di prima. 404 se l'innesco non c'è; 422 se non è un
  evento o un PG non c'è.

Leggono il presente di un PG (D472): i suoi inneschi (`scattato`, `secondi_rimasti`, la registrazione), il calendario
letto da lui o dal Master come lui (`adesso`, `quando`), la data di una sua pagina del diario scritta senza data.

## Il tempo fuori dagli scontri (`/api/tempo`, solo master)
Il tempo si misura in secondi e passa in un solo modo (D15): a fine turno negli scontri e sulla scheda, oppure quando il
Master lo fa passare da qui, scegliendo chi, per quanto e facendo cosa. Le regole di rigenerazione stanno nei dati di ogni
risorsa, una per contesto: senza una regola per il contesto scelto la risorsa non si rigenera. Le durate degli status
addosso ai PG scalano comunque, in qualsiasi contesto, e a zero lo status scade; i perenni restano. **Un danno o una cura
a turno agisce anche qui (D48)**: una volta per ogni turno di 6 secondi trascorso e fino alla scadenza (3 turni rimasti =
3 scatti, l'ultimo insieme alla scadenza; uno status perenne scatta ogni 6 secondi), con lo stesso calcolo dell'inizio
turno in uno scontro (intensità × stack, resistenze, scudi, anti-cura), sugli HP del PG, mai sotto zero né oltre il
massimo. Rigenerazione e scatti si intrecciano nel tempo, quindi il risultato non dipende da come il tempo viene diviso.
A zero HP uno status non agisce. Anche le ricariche a
turni della plancia (`combat.cooldowns`) scalano in qualsiasi contesto (D39): una ricarica può avere `secondi` (il tempo
rimasto) accanto a `turns` (ciò che si mostra, per eccesso). **«Alla scadenza applica» (D113 §6, D131)**: uno status
scaduto che lo dichiara applica la sua applicazione di status (stack, intensità, probabilità come dice); a tempo con
`durata − il tempo passato dopo la scadenza` (se anche quello scade, scatta subito il successivo; al più 100
passaggi), perenne o «finché l'origine lo mantiene» senza togliere nulla. Lo status che arriva ha **l'origine di quello
scaduto** (veicolo, abilità, chi l'ha usata; D55), che lo mantiene se la durata è «finché l'origine lo mantiene».
Nessuna chiave nuova nella risposta: la riga del registro aggiunge «alla scadenza: …» (senza i nomi nascosti).
- `GET /api/tempo/contesti` → `{contesti: [{id, nome, turno_scontro: bool, riposo: bool, rigenerazioni: [{risorsa, ogni_secondi, formula}]}],
  turno_secondi: 6, riposo: {contesto_id, nome, secondi} | null, portatori_proposti: [{tipo, id, nome}], proposti: int[],
  proposti_origine: "sessione" | "conta"}`. D510: i PG proposti sono quelli al tavolo: i presenti della sessione in
  corso (D406, `sessione`), oppure, se la sessione non lo dice, i PG del gruppo che contano nel tempo (D470: nella
  conta, non esclusi da un evento, non fermi; senza un gruppo con PG, tutti quelli che contano: `conta`). Le attività
  di partenza comprendono anche «Veglia» e «Viaggio» (D510).
  `portatori_proposti` = chi la scelta propone (D125: tutti i membri del primo gruppo che ne ha, PG, PNG ed esemplari
  di creature: D15, D29); `proposti` = gli id dei soli PG fra loro. I contesti sono voci aperte del catalogo (oggi
  Combattimento, Fuori combattimento, Meditazione, Riposo); `turno_scontro` segna quello usato a fine turno, `riposo`
  quello usato dal «Riposo del gruppo» (D56). Il `riposo` in fondo dice quale è e la durata proposta al Master, in
  secondi (seed: 28.800); `null` se nessun contesto è quello del riposo.
- `POST /api/tempo/avanza` `{char_ids?: int[] (max 200), portatori?: [{tipo: "pg"|"npc"|"creatura", id}] (max 200),
  secondi: int (1–31.622.400), contesto_id: int, muove_orologio?: bool (vero)}` (almeno un portatore, 422 altrimenti) →
  `{secondi, contesto: {id, nome}, personaggi: [{tipo, id, name, recuperato: {codice: quantità}, resources, maxes, scaduti, pronte,
  scatti, a_terra}]}`. **Ogni portatore passa per la stessa via** (D15, D29, D125): un PNG o un esemplare di creatura
  rigenera, vede scadere i suoi status, subisce danni e cure a turno. Un esemplare non ha statistiche: il massimo delle
  sue risorse è quello che lo scontro gli ha scritto (`pg_risorsa.massimo`); senza, il valore attuale. Solo un PG ha la
  riga nel registro della plancia. `pronte` comprende le cariche degli oggetti tornate («Bacchetta (cariche)», D166).
  `scaduti` = i nomi degli status terminati; `pronte` = le abilità la cui ricarica è finita; `scatti` = `[{nome, scatti,
  hp, nascosto}]`, per ogni danno o cura a turno che ha cambiato gli HP: quante volte è scattato e di quanto in tutto;
  `a_terra` = gli HP sono arrivati a zero. La risposta è per il Master e nomina anche gli status nascosti; la riga nel
  registro del PG no («…, Veleno −30 HP, status terminati: Veleno»; per uno nascosto «altro −15 HP»).
  **D261**: l'orologio della campagna avanza degli stessi secondi; la risposta porta `ora_gioco` (l'ora nuova).
  **D268**: con `muove_orologio: false` il tempo passa solo per i portatori scelti e l'orologio resta dov'è.
  **D388 (il tempo pigro, revisione 0092)**: un PNG o un esemplare scelto che era rimasto indietro sull'orologio vive
  prima il tempo che gli mancava (riposando, sotto), poi questo; da lì ha vissuto fino all'ora nuova (con
  `muove_orologio: false`, oltre l'orologio: quando il mondo lo raggiunge non rivive niente). **Chi non è scelto** non
  resta fermo: ogni rotta che legge un PNG o un esemplare (la scheda, uno scontro, gli status, il tempo che passa) gli
  fa vivere il tempo che manca nel contesto del «Riposo del gruppo»; una lettura che non salva lo rifà uguale alla
  prossima. Un esemplare morto non vive. L'orologio che torna indietro non toglie il tempo vissuto. I PG restano
  come prima.
  **D358**: `inneschi: [{id, azione, scatti, avviso}]` = gli inneschi scattati in questo passo (prima non lo erano, o
  meno volte), che aspettano il Master in `/api/inneschi`.
  **D469 (revisione 0108)**: il presente di ogni PG scelto avanza di `secondi` (con o senza l'orologio); chi non è
  scelto resta dov'era. Un PG fermo nel tempo (D471) non vive questo tempo: non è fra i `personaggi` ed è in
  `fermi: [{tipo, id, nome}]`. Lo stesso per il riposo del gruppo e il «Turno successivo» di un incontro; i round dello
  scontro strutturato muovono i presenti dei PG che combattono, e «Annulla» li riporta indietro (D270). La fine turno
  sulla scheda non muove il presente.
- `GET /api/tempo/orologio` → `{ora_gioco, calendario: {secondi, testo, date}}`: l'orologio della campagna (D261), in
  secondi di gioco; lo fanno avanzare anche il riposo del gruppo, il «Turno successivo» di un incontro e i round dello
  scontro strutturato, non la fine turno sulla scheda. Lo zero è l'apertura dell'MMO: la campagna di esempio parte dal giorno 100
  (8.640.000, D269). `calendario` (D380) è la lettura di quell'ora nei calendari: `testo` nel principale
  («11 Quarto mese 1844 · 00:00»; senza calendari «Giorno 100 · 00:00»), `date` una per calendario (il principale per
  primo): `{calendario_id, anno, mese: {id, nome, ordine}, giorno, giorno_anno, settimana: {id, nome}|null,
  era: {id, nome}|null, ora, minuto, secondo, testo}`. Ogni rotta che dava `calendario` accanto a un'ora (scadenze,
  inneschi, avvisi) dà questa stessa forma.
- **I calendari** (D380, revisione 0086; `app/calendari.py`): letture dell'orologio, voci del catalogo (tipo
  `calendario`). `GET /api/calendari` (chiunque; `?archiviati=true` solo il Master, 403 altrimenti) →
  `[{id, nome, descrizione, principale, archiviato, rapporto: {num, den}, inizio: {anno, giorno, secondi},
  settimana_scarto, mesi: [{id, nome, giorni}], settimana: [{id, nome}], ere: [{id, nome, dall_anno, all_anno|null}]` (la fine esclusa: l'anno in cui
  comincia l'era dopo), `apertura: <data all'ora 0>}]`, il principale per primo. `rapporto` = secondi del calendario per secondo di gioco
  (Aethermoor 1/1, il mondo reale 1/3). `POST /api/calendari` (Master, 201) e `PATCH /api/calendari/{id}` (Master)
  `{nome, descrizione?, principale?, archiviato?, rapporto, inizio: {anno, mese (ordine da 0), giorno (da 1), ora?,
  minuto?}, mesi: [{id?, nome, giorni}], settimana?: [{id?, nome}], settimana_apertura?: int|null, ere?: [{id?, nome,
  dall_anno, all_anno|null}]}` (nel PATCH tutto facoltativo): i mesi, i giorni e le ere con `id` restano quelle righe
  (rinominate o riordinate), senza nascono, quelle che mancano spariscono. `settimana_apertura` = l'indice del giorno
  della settimana all'apertura (assente: resta quello di prima, se c'è ancora). Diventare principale toglie il
  principale all'altro; il principale non si archivia né smette di esserlo da sé. 422 per nomi doppi (mesi, giorni,
  ere, calendari), ere sovrapposte, un'apertura che non c'è. Cambiare un calendario non sposta l'orologio né le
  scadenze: cambia come si leggono.
  **D510 (revisione 0124): le lune**, facoltative. Ogni calendario ha anche `lune: [{id, nome, ciclo_giorni,
  fase_zero, fasi: string[]|null}]`, e `POST`/`PATCH` accettano `lune?: [{id?, nome (≤40), ciclo_giorni (>0, ≤100.000,
  anche con i decimali, in giorni del calendario), fase_zero (0 ≤ x < 1: la frazione del ciclo all'ora zero
  dell'orologio, 0 nuova, 0,5 piena; di partenza 0), fasi?: 2–30 nomi dalla luna nuova (vuote: quelle di partenza)}]`
  (al più 10; come le ere: con `id` la stessa riga, `[]` le toglie). `GET /api/calendari/luna?ora=` (chiunque; di
  partenza l'orologio adesso) → `{ora, lune: [{calendario_id, calendario, luna_id, nome, ciclo_giorni, fasi, fase:
  {indice, nome, frazione}, prossima_nuova, prossima_piena}]}`: le due prossime sono ore dell'orologio dopo `ora` (mai
  `ora` stessa). Servono a scrivere una data: un evento non è legato alla luna.
- **Le strade** (D510, revisione 0124; `app/viaggi.py`, solo il Master, 403 altrimenti): `GET /api/viaggi/mezzi` →
  `[{id, nome, distanze}]` (seme: «A piedi», «A cavallo»); `POST /api/viaggi/mezzi` `{nome}` (201; 422 per un nome
  doppio); `PATCH /api/viaggi/mezzi/{id}` `{nome}`; `DELETE /api/viaggi/mezzi/{id}` (204; 409 se una distanza lo usa).
  `GET /api/viaggi/distanze?possedimento_id=` → `[{id, da: {id, nome}, a, mezzo: {id, nome}, ore, nota, ritorno,
  ritorno_scritto}]` (tutte, o quelle che toccano il possedimento); `PUT /api/viaggi/distanze` `{da_id, a_id, mezzo_id,
  ore (>0, ≤8.784), nota?}` scrive o riscrive la riga in quel verso (422 per partenza = arrivo); `DELETE
  /api/viaggi/distanze/{id}` (204). Una riga vale anche al ritorno finché non c'è la riga del ritorno. `GET
  /api/viaggi/proposta?da_id=&a_id=&mezzo_id=` → `{da, a, mezzo, ore|null, secondi|null, diretta|null}`: le ore che
  «Il tempo passa» propone (vuote se la distanza non è scritta; `diretta` falso = dalla riga del ritorno). Eliminare un
  possedimento toglie le sue distanze.
- **Il calendario** (D382; `app/calendario.py`, la lettura unica di ciò che è datato): `GET /api/calendario`
  `?da=&a=` (secondi dell'orologio; di partenza un mese prima e tre dopo l'adesso; al massimo 50 anni di gioco, 422
  oltre o all'indietro), `&pg_id=`, `&genere=` e `&entita=tipo:id` (ripetibili) → `{adesso: <data>, da, a, pg: {id,
  nome}|null, orologio?: <data>, troncato, voci: [{chiave, ora, fine|null, genere, dato: {tipo, id}, testo, entita: [{tipo, id, nome}],
  stato, quando: passato|in_corso|futuro, data, data_fine|null}]}` in ordine di ora. `genere`: missione (dall'apertura
  alla chiusura di una partecipazione), scadenza (di un finale), innesco (ogni volta che scatta nella finestra, le
  ricorrenze comprese), mandato (la fine), vassallaggio, relazione, storia (dei regni), reputazione, posizione. `dato`
  è ciò che il Master rivela nella visione. D504: `orologio` (solo al Master) è l'ora del mondo; con `pg_id` `adesso` è
  il presente di quel PG (D472). Il Master vede tutto, o come un PG con `pg_id`; il giocatore guarda con un
  suo PG (`pg_id`, altrimenti il primo; un PG non suo: 404) e vede ciò che quel PG sa. Oltre 3000 voci `troncato`.
  `evento` (D383): ogni volta di un evento; con una durata `fine` è la fine, e compare anche se è cominciato prima
  della finestra. Un evento pubblico lo sanno tutti. Il testo di un evento del mondo è il solo testo (degli altri
  inneschi «chi lo possiede: testo»).
  D387 (revisione 0091): il genere `obiettivo` (un obiettivo spuntato, all'ora di gioco della spunta; gli obiettivi
  spuntati prima della 0091 non l'hanno) e in ogni voce `delta: [{entita: {tipo, id, nome}, misura: reputazione |
  possedimenti, verso: {tipo, id, nome} | null, valore}]`: ciò che la voce cambia e la fonte conosce (un cambio di
  reputazione verso qualcuno; un possedimento che passa di mano: −1 a chi lo perde, +1 a chi lo prende).
- **Le porzioni** (D387, `app/porzioni.py`), solo il Master (403 per gli altri): `GET /api/calendario/porzioni` →
  `Porzione[]`; `POST /api/calendario/porzioni` `{nome, da_ora, a_ora | prima_s, dopo_s, generi?, entita?: [{tipo,
  id}], pg_id?}` → `Porzione` (201); `PATCH /api/calendario/porzioni/{id}` (i campi inviati: mandare la finestra fissa
  toglie la relativa e il contrario) → `Porzione`; `DELETE` (204). `Porzione = {id, nome, modo: fissa|relativa, da_ora,
  a_ora, prima_s, dopo_s, generi, entita: [{tipo, id, nome}], pg: {id, nome}|null, da, a, data_da, data_a}` (`da`, `a`:
  la finestra adesso; una relativa segue l'orologio). Entità: pg, npc, regno, possedimento, missione, vassallaggio.
  422 per una finestra rovesciata, mancante, doppia o più lunga di 50 anni, un genere sconosciuto, un'entità che non
  c'è; 409 per un nome già usato (senza badare alle maiuscole).
  D389: il terzo modo è **una sessione del tavolo**: `{sessione: N}` o `{sessione_ultima: true}` (segue la sessione in
  corso); `modo: sessione`, e la porzione ha anche `sessione` (il numero, l'ultima: quella di adesso) e
  `sessione_ultima`. Una sessione senza ora d'inizio ha `da`, `a`, `data_da`, `data_a` null e la lettura è 409. 422 per
  una sessione che non c'è ancora, o per numero e ultima insieme.
- **Le sessioni del tavolo** (D389, `app/sessioni.py`): `GET /api/calendario/sessioni` (tutti) → `[{id, numero,
  ora_inizio, data, fine, data_fine, corrente}]`, dalla prima alla corrente (`fine`: l'inizio della sessione dopo che
  ha un'ora, null per l'ultima); `PATCH /api/calendario/sessioni/{numero}` `{ora_inizio | null}`, solo il Master → lo
  stesso elenco (404 per una sessione che non c'è ancora). L'inizio di ogni sessione è una voce del calendario
  (genere `sessione`), per tutti.
  D406 (revisione 0100): ogni sessione ha `presenti` (gli id dei PG al tavolo; null = non lo dice).
  `PUT /api/calendario/sessioni/{numero}/presenti` `{pg_ids}`, solo il Master → lo stesso elenco (404 per una sessione
  che non c'è ancora o un PG che non esiste). **D444** (revisione 0103): `pg_ids: []` dice «nessuno al tavolo» e
  `presenti` torna `[]`; `pg_ids: null` (o assente) toglie la dichiarazione e `presenti` torna null («tutti»). Un PG
  creato con una sessione dichiarata entra fra i presenti. Le azioni di gruppo (riposo del gruppo, scontro con
  `tutti`, bottino) toccano solo i presenti.
- **Il racconto della sessione** (D409, `app/racconto.py`): `GET /api/calendario/sessioni/{numero}/racconto?pg_id=`
  (tutti) → `{numero, corrente, ora_inizio, data, fine, data_fine, tempo_passato_s, adesso, presenti: [{id, nome}],
  gesti: [{id, ora_gioco, data, chi, abilita, bersagli: [nome], esito}], scontri: [{id, nome, esito (vittoria |
  sconfitta | chiuso | in corso), round, ora_inizio, data_inizio, ora_fine, data_fine, durata_s, alleati: [{nome,
  a_terra, uscito}], sconfitti (chi è inerme, anche se poi è uscito), fuggiti (chi è uscito in piedi), in_piedi}],
  diario: [{id, titolo, pg, ora_gioco, data, visibilita}],
  ricompense: [{id, pg_id, pg, exp_pct, oggetto_id, oggetto, quantita, scontro_id, scontro, incontro_id, ora_gioco}]}`.
  I gesti sono gli usi fuori dagli scontri. Il Master vede tutto (con `pg_id` come quel PG); il giocatore i gesti e
  gli scontri dei suoi PG, le loro ricompense, le pagine del diario sue e del gruppo, e «qualcuno» per chi il PG con
  cui guarda (`pg_id`, altrimenti il primo) non conosce. **D423**: se la sessione dice chi era al tavolo e un suo PG
  c'era, anche i gesti fatti in sua presenza (non di un PG assente: `presente: true`, `esito` vuoto, `abilita` =
  «un'abilità» se la visione non gliela mostra) e gli scontri della sessione. **D419**: il Master riceve anche
  `regole` (i cambi di regola della sessione, come `GET /api/regole/storia`). 404 per una sessione che non c'è.
  **D450**: in più `cadute [{scontro_id, scontro, round, evento: a_terra|rialzato, chi, da}]` (dagli scontri giocati
  dopo D450), `improvvisati [{id, ora_gioco, data, chi, abilita, scontro_id, livello?}]`, `backlash [{id, ora_gioco,
  data, chi, abilita, scontro_id, fascia, fascia_nome, gravita?, tiro?}]`; una pagina del `diario` sta nella sessione
  della sua data di gioco e porta `scritta_nella_sessione` quando è stata scritta in un'altra.
- `GET /api/calendario/porzioni/{id}/lettura` → `{porzione, adesso, voci, troncato, riepilogo: [{entita: {tipo, id,
  nome}|null, generi: {<genere>: {voci, cominciate, finite}}, misure: [{misura, verso, valore}]}]}`: le voci della
  porzione (con il suo filtro e la visione del suo PG) e, per entità, quante per genere (cominciate: l'ora nella
  finestra; finite: la fine nella finestra) e i delta sommati. Con un filtro di entità, il riepilogo è solo di quelle;
  `entita` null = le voci di nessuno (il mondo).
- `GET /api/calendario/confronto?a=&b=` → `{a: {porzione, voci, troncato}, b: {…}, adesso, righe: [{entita, a: riga |
  null, b: riga | null, differenza: {generi: {<genere>: voci B − voci A}, misure: [{misura, verso, a, b,
  differenza}]}}]}`: le due porzioni lette adesso, affiancate entità per entità.
- **Gli eventi personali** (D383, `app/eventi.py`): `GET /api/calendario/eventi` → `Innesco[]` (gli eventi dei PG di
  chi chiede). `POST /api/calendario/eventi` `{pg_id, testo, prossima_ora? | tra_s?, ogni_s?, durata_s?}` → `Innesco`
  (201): un evento del PG, che non avvisa il Master. `PATCH /api/calendario/eventi/{id}` `{testo?, prossima_ora?,
  ogni_s?, durata_s?}` → `Innesco`; `DELETE` (204). Un PG o un evento non suo, o un innesco che non è un evento: 404;
  un testo vuoto o un campo in più: 422.
- `POST /api/calendario/eventi/proposte` `{pg_id, testo, prossima_ora? | tra_s?, ogni_s?, durata_s?, pubblico?,
  motivazione?}` → la richiesta (201), una decisione `evento` (D13) con l'ora fissata adesso. Accettata (anche
  ritoccata), l'evento nasce del mondo, non avvisa, e il PG lo sa. Un PG non suo: 404; senza quando: 422.
- `PUT /api/tempo/orologio` `{ora_gioco: int (0–31.622.400.000), anteprima?: bool}` → `{ora_gioco, prima, calendario,
  anteprima, scadenze: [{effetto: "scade"|"riapre", missione_id, missione, partecipazione_id, titolare, finale_id,
  finale, scade_a, calendario}], avviso: string}`: **il Master regola l'orologio** (D269), avanti o indietro. Non è
  tempo vissuto: nessun portatore rigenera né scala. `scadenze` sono quelle che il cambio attraversa nelle
  partecipazioni aperte (avanti scadono, indietro si riaprono; un finale raggiunto o di una partecipazione chiusa resta
  com'è); `avviso` il testo per il Master, vuoto se nessuna. Con `anteprima` non cambia nulla. 422 fuori dai limiti.
  D468 (revisione 0108): i presenti dei PG che erano all'ora del mondo la seguono; chi era avanti o indietro resta.
  422 «fai passare il tempo in più volte» se per un PG servirebbero più di 20.000 scatti calcolati uno per uno (una
  situazione che non cambia più, a zero HP o al massimo, si salta in un passo e non conta): non cambia nulla.
  Ogni regola è un ritmo, applicato al tempo trascorso (D38): `formula × secondi / ogni_secondi`, con i decimali (59 s con
  una regola al minuto = 59/60 della regola). Il risultato non dipende da come il tempo viene diviso. `recuperato` è
  esatto e può essere negativo (una risorsa che si disperde). Mai oltre il massimo, mai sotto zero. Chi recupera qualcosa,
  perde uno status o ritrova pronta un'abilità riceve una riga nel registro del combattimento («Passano 1 h (Fuori combattimento): HP +1.140,
  status terminati: Veleno.»).
  404 se un PG o il contesto non esiste (o è archiviato), 422 per durata o corpo non validi, 403 per i giocatori.

## Le routine (`/api/routine`, D381, D390, revisione 0094)

Il passo R-1: il modello, l'approvazione, quando si fa (`app/routine.py`). Una routine di un PG non suo è 404.
- `GET /api/routine?pg_id=` → `[{id, pg_id, nome, stato: proposta|approvata|rifiutata, priorita, contesto: {id, nome},
  passi: [{ordine, abilita_id, abilita, specie_id, specie, livello, oggetto_id, oggetto, durata_s, testo}],
  stop: [{risorsa_id, sotto_pct}], quando: Innesco|null, richiesta_id}]`.
- `POST /api/routine` (201) `{pg_id, nome, contesto_id, passi: [{abilita_id?, specie_id?, livello?, oggetto_id?,
  durata_s?}], stop?: [{risorsa_id, sotto_pct (1–99)}], motivazione?}`: del giocatore nasce `proposta` con una
  richiesta di decisione «routine» (il contenuto è il modello, accettabile ritoccato); del Master `approvata`. 422
  per un passo senza preda né durata, una preda senza livello, un id che non c'è.
- `PATCH /api/routine/{id}` (i campi inviati: `nome`, `contesto_id`, `passi`, `stop`, `motivazione`): il nome è
  libero; contesto, passi e stop del giocatore rimettono in approvazione (la richiesta di prima si ritira).
- `DELETE /api/routine/{id}` (204): il modello e il suo blocco.
- `PUT /api/routine/{id}/quando` `{prossima_ora | tra_s, ogni_s?, durata_s, prevale?: questa|altre}`: un innesco
  «routine» del PG. **409** `{detail, conflitti: [{routine_id, nome, ricorrente, volte, prima_ora, priorita}]}` se il
  blocco si sovrappone ad altre routine del PG e manca `prevale`. `DELETE /api/routine/{id}/quando`: non si fa più.
- `GET /api/routine/agenda?pg_id=&da=&a=` (di partenza da adesso a 7 giorni dopo, al più un anno) → `{adesso, da, a,
  blocchi: [{routine_id, nome, inizio, fine, stato, superata_da: {id, nome}|null}]}`. Nel calendario i blocchi sono
  voci «routine», con `stato` «superata» dove prevale un'altra routine.
- `GET /api/routine/contesti` (anche il giocatore) → `{contesti: [{id, nome, turno_scontro, riposo, rigenerazioni:
  [{risorsa, ogni_secondi, formula}]}]}`: i contesti fra cui si sceglie `contesto_id`, senza i portatori proposti di
  `GET /api/tempo/contesti` (che resta del Master).

- **Un passo che raccoglie** (D716, revisione 0178) ha `progetto_id` (la ricetta) e `possedimento_id` (il luogo), con `durata_s`: i soli due campi oltre alla
  durata. `GET /api/routine/raccolte?pg_id=` dà le ricette con cui il PG raccoglie e i luoghi in cui quella cosa si trova, fra quelli che chi chiede conosce.

## Improvvisati, visti, grimori (`/api/improvvisati`, D401–D405, revisione 0099)

Un PG non suo è 404 per il giocatore; una definizione non valida è 422.
- `POST /api/improvvisati/bozza` `{pg_id, fonti?: [id], visti?: [id]}` → `Definizione` con `livello_lancio` (il più alto
  delle fonti, o null), `livello_da_confermare: true`, `mech_testo`. **Fusione (D402)**: le fonti sono incantesimi del
  PG; sfere unite, effetti accodati. **Imitare (D403)**: dai visti del PG, solo le sfere che riconosce. Se non ne
  riconosce nessuna, la bozza ha `avviso` («scegli almeno una sfera», scelta 5364).
  **D446**: in più `scelte?: {parte: indice | "tutte"}` (le parti di una fusione: `sfere`, `livello`, `rischio`,
  `colpire`, `azione`, `durata`, `effetto:<op>`, `bersaglio:<op>`, `etichette`, `interazioni`, `rider`). La risposta ha
  in più `sorgenti: [{indice, tipo: fonte|visto, id, nome}]`, `parti: [{chiave, nome, opzioni: [{valore, testo}],
  default, scelta}]`, `scelte` e `fonti_massime`. Una parte sconosciuta o un valore fuori dalle opzioni → 422; più fonti
  di `fonti_massime` (la regola `fusione_fonti_base`, 2, o il flag `fusione_ampia` di un'abilità del PG) → 422.
- `GET /api/improvvisati/visti?pg_id=` → `{visti: [{id, at, pg_id, scontro_id, uso_id, abilita_id, chi: {tipo?, id?,
  nome}, nome, descrizione (il testo dell'effetto visto), sfere: [{id, nome}]}]}`, dal più recente (gli ultimi 100).
- `GET /api/improvvisati/pg/{pg_id}` → `{usi: [Uso improvvisato] (gli ultimi 50), grimori: [{oggetto_istanza_id,
  oggetto_id, nome, slot, liberi, in_attesa (D447: gli slot tenuti dalle richieste in attesa, fuori da `liberi`), scritti: [{abilita_id, nome, uso_id, scritto_at}]}], sfere: [{id, codice, nome,
  studiata}], incantesimi: [{id, nome, livello_lancio}]}`: le sfere fra cui comporre (una non studiata vale grado 0) e
  gli incantesimi del PG da fondere.
- `POST /api/improvvisati/proposta` (201) `{pg_id, definizione, motivazione?}` → `Ticket` di decisione «incantesimo»:
  proporre l'improvvisato come incantesimo permanente (D402).
- `POST /api/improvvisati/usi/{id}/consolida` `{modo: "pratica"|"grimorio", oggetto_istanza_id?, motivazione?}` (D404,
  D447): sempre `{richiesta: Ticket}` (con `uso_id` nel contenuto). Con `grimorio` il contenuto porta anche
  `oggetto_istanza_id`: la copia è del PG e ha uno slot libero (contando le richieste in attesa), che resta tenuto.
  Accettata, il PG impara l'incantesimo al Grado I · 1% e lo slot si riempie; il risultato ha `grimorio`. 422 senza slot
  liberi o se il PG lo conosce già.
- `POST /api/improvvisati/grimorio` (201) `{pg_id, oggetto_istanza_id, descrizione (3–4000), nome?, motivazione?}` (D447)
  → `Ticket` di decisione «incantesimo» con `oggetto_istanza_id` e senza sfere: il giocatore descrive l'incantesimo a
  parole, il Master lo contestualizza accettando con modifiche (sfere, meccanica, `livello_lancio`; senza → 422 «il
  grimorio chiede la definizione»). Costo e ricarica non scritti vengono dalla regola (D427).

## Master
- `GET /api/campaign` → `{id, name, session: int, master_name}`. Le quest della campagna (`open_quests`) e
  `PATCH /api/campaign/quests/{id}` non ci sono più (D244, revisione 0060): vedi «Missioni».
- `POST /api/campaign/session` `{presenti?: [pg_id]}` → campagna con `session`+1; la sessione nuova comincia all'ora di
  gioco di adesso (D389). D406: senza `presenti` restano al tavolo i PG della sessione di prima.
- `GET /api/npcs` → `Npc[]`; `POST /api/npcs`; `PATCH /api/npcs/{id}` (campi testuali, fra cui `note`: le note del Master, D536)
  Passo 11: `POST` accetta `razza_id` oppure `razza_nome` (creazione al volo); `race` non si scrive più (422 in `POST` e
  `PATCH`). In `Npc`: `race` = il nome della razza del catalogo ("" se non ne ha), `razza: {id, nome} | null`. D107: `race_vecchia` non c'è più.
- `POST /api/npcs/{id}/interactions` `{text}` → `Npc` (aggiunge a `history` `{session, text, at}` e aggiorna `last` = "Sessione N — text")
  `Npc = {id, name, level, race, place, role, note, last, secret, history: {session, text, at}[], dettaglio: "comparsa"|"scheda"|"completa", scheda: Scheda|null}`
  `scheda` è `null` per i PNG scritti a mano prima della sezione PNG; vedi sotto.
- `GET /api/issues` → `{id, title, text, sev: "bad"|"warn", resolved: bool, decision: str|null}[]`; `PATCH /api/issues/{id}` `{resolved?, decision?}`

## Sezione PNG (`/api/png`, solo master)
Preset come voci del catalogo (D515: `/api/preset`, Mondo → Catalogo → Preset; vedi `backend/app/png/LEGGIMI.md`),
motore in `backend/app/png/` che li legge dal database. Niente file YAML né `python -m app.png` (blocco 3, P-8). Le
rotte lavorano **per id** (P-6); le chiavi di prima valgono ancora e un id vince sulla chiave. Le schede sono righe di
`npcs`: nome e livello nelle colonne, il resto in `scheda`. Vita e danno non si salvano mai.
- `GET /api/png/catalogo` → `{ruoli, eta, razze: {id, chiave, preset_id, nome, descrizione, eredita_id}[], regni:
  {id /* l'organizzazione */, chiave, nome}[], insediamenti: {id /* il tipo di possedimento */, chiave, nome}[], zone:
  {id /* il possedimento */, chiave, nome, regno, insediamento}[], modello_numeri}`. Di una razza `id` è la razza del
  catalogo, di un ruolo e di un'età il preset. D289: l'identità dei regni arriva dal database.
- Gli strati per id: `{ruolo_id, eta_id?, razza_id?, regno_id?, insediamento_id?, zona_id?, ritocchi?}` (oppure le
  chiavi `ruolo`, `eta`, `razza`, `regno`, `insediamento`, `zona`). `zona_id` è il possedimento di una zona scritta:
  porta regno e tipo di luogo ma non colloca il PNG (per collocarlo c'è `possedimento_id`). 422 senza ruolo.
- `POST /api/png/componi` `{…strati}` → `{strati, campi: {campo: {valore, da, dove, nota}}, elenchi, atteggiamento: {frequenze, storia}, canone, motivo_richiesto, avvisi, errori}` (422 se uno strato non esiste)
- `GET /api/png/confronta/{ruolo_id}?regno_id&insediamento_id` → varianti di razza: solo ciò che cambia rispetto
  all'umano (nell'editor dei preset, scheda «Varianti di razza»)
- `POST /api/png/nuovo` `{…strati, seme?, nome?, livello?, genere?, campi?: {vuole…contraddizione, voce, perche_qui}, ritratto?: {descrizione, immagini}, salva?: bool, partita?}` → `{scheda, avvisi, errori, composizione, combattimento, seme, npc?}`; 422 con il testo degli errori se la composizione chiede un motivo. I campi scritti a mano vincono su quelli pescati; con `salva` crea il PNG come scheda (bozza) con lo stato della partita. È lo stesso percorso del wizard PNG della Forgia (`kind: "npcs"`, bozza con gli stessi campi più `storia` e `knows`/`debts`), che salva una scheda completa
- Immagini del ritratto: al più 6, data URL `image/jpeg|png|webp` già ridotte dal browser (lato lungo 512 px), al più 300 kB ciascuna
- `POST /api/png/comparse` `{regno_id?, insediamento_id?, zona_id? (o le chiavi), quante: 1-30, ruoli_id?: [id] (o
  `ruoli`), seme?, salva?}` → `{comparse: {nome, ruolo, razza, eta, livello, tratto, difetto, atteggiamento, voce, provenienza}[], seme, avvisi, npc?}`
- `GET /api/png/schede?luogo=valeria/alba-chiara` → `Npc[]` con scheda
- `POST /api/png/in-blocco` (D496, `app/routers/crea_in_blocco.py`) `{png: [{rif, ruolo, eta?, razza?, regno?+insediamento? |
  zona?, ritocchi?, nome?, livello?, genere?, seme?, campi?, possedimento_id?}], persone: [{rif, nome, nota?}],
  legami: [{da, a, tipo, nota?, reciproco?, visibile_a?: [pg_id]}], membri: [{chi, organizzazione_id, rango_id?}],
  partita?, prova?}`: PNG dal generatore, persone segnaposto del Master, legami del Master e membri in una richiesta.
  `da`, `a`, `chi`: `@rif` della richiesta o la chiave di chi c'è già (`pg:`, `png:`, `per:`, `org:`, `pos:`). Al più
  60 righe per sezione. **Tutto o niente** (422 «Niente è stato creato. Legame 3 di 4: …»); con `prova` controlla e
  non salva. → `{png: [{rif, key, id, nome, livello, ruolo, razza, possedimento, avvisi}], persone: [{rif, key, id,
  nome}], legami: [{id, da, a, tipo, da_nome, a_nome}], membri: [{chi, nome, organizzazione, organizzazione_id}],
  testo, prova}`. Solo il Master. D515 (P-5): ogni PNG ha anche `dal_contesto: [{fonte, fonte_tipo, concessione_id,
  oggetto_id, oggetto, testo, vincolata}]`, ciò che gli danno le fonti del suo contesto (il luogo, il tipo del luogo,
  le organizzazioni, i ranghi): con `prova` è la proposta, vista prima di salvare.
- `GET /api/png/in-blocco/vocabolario` → `{ruoli, eta, razze, regni, insediamenti, zone, tipi_legame, organizzazioni
  (con i ranghi), possedimenti, pg, png, persone}`: i valori che la richiesta accetta, con le chiavi (D496).
- `PATCH /api/png/schede/{id}` `{nome?, livello?, possedimento_id? (D496: null lo toglie; 404 se non c'è), campi: {vuole|teme|difetto|forestieri|prezzo|vita|contraddizione|voce|tratti|sa|dicerie|puo_dare|conta|perche_qui|motivo|corporatura|addestramento|profilo|mestiere|ricchezza|genere|eta|ritratto: …}}` → `{npc, errori, avvisi}`; 422 per altri campi (Vita, danno…)
- `GET /api/png/schede/{id}/combattimento` → `{combatte, vita?, danno?, formula_vita?, formula_danno?, modello, livello, taglia, rarita, addestramento, abilita, rango, nota?}` (calcolato, non salvato); 409 per i PNG senza scheda dai preset
- `POST /api/png/schede/{id}/promuovi` → comparsa → scheda → completa (aggiunge campi, non riscrive)
- `POST /api/png/schede/{id}/aggiorna` `{partita?, giorno?, affinita?, eccezione?, prima_impressione?, motivo?, memoria?: string[], legami?: string[], morto?: causa}` → `{npc, avvisi}` (Taratura §4: +1 per interazione e per giorno, perdite doppie; avvisa e obbedisce)
- `GET /api/png/schede/{id}/riga` → `{celle, markdown}`: la riga per la tabella PNG di una scheda di zona
- `GET /api/png/controlla` → `{errori, avvisi: {dove, testo, genere: "avviso"|"proposta"|"null"}[], prove, prove_ok}`

## Forgia del Master (solo master)
Wizard di creazione dei contenuti (porting di `mockup/screens/forgia.js`, `wizards-master.js`, `wizards-magia.js`) e libreria della campagna.
Tutte le rotte `/api/forge/*` sono solo master (403 per i player). Regole e costanti in `backend/app/rules.py` (sezione «Forgia del Master»),
logica dei wizard (validazione per passo, anteprima, voce, assegnazione) in `backend/app/forge.py`. Decisioni del 20/11/2026: `docs/PROPOSTE.md`.

`ForgeKind = "skills"|"classes"|"races"|"titles"|"npcs"|"encounters"|"spells"|"miracles"|"items"` (wizard Skill, Classe, Razza, Titolo, PNG, Incontro, Incantesimo, Miracolo, Oggetto).

- `GET /api/forge/meta` → opzioni dei wizard: costanti (`weapon_grade_rows`, `class_types`,
  `sizes`, `difficulty`, `drop_kinds`, `spheres`, `metamagic`, `sphere_meta`, `zones`, `ley_lines`, `backlash_bands`,
  `gods`, `natures`, `favor`, `against`, …), `steps: {ForgeKind: [etichette dei passi]}`, `rarities`, `roman`, `grades`,
  `stats: [{code, name}]` e `stat_codes` (le quattro statistiche di sistema più tutte le emergenti del catalogo), `assignable`, `characters: [{id, name, level, classe, exp_pct}]`,
  `library_skills`, `known_titles` (libreria + titoli dei PG), `classes` e `races` (i nomi dei due cataloghi, passo 11), `kingdoms`, `session`.
  `spheres`, `compat_notes`, `sphere_meta` e `gods` non sono più costanti: vengono dal catalogo (sfere e dei non archiviati,
  nell'ordine del catalogo), con la stessa forma di prima.
  D535 (revisione 0135): `categorie_skill` = [{id, nome, primo_grado, nomi}], le categorie delle skill non archiviate;
  `elenchi` = {ambiente, categoria_bottino, modo_acquisizione, rapporto_razze}, ognuno [{id, tipo, nome, descrizione,
  abbozzo, archiviata}]. Una bozza li indica per id: `categoria_id` e `metodo_id` (skill), `ambiente_id` (incontro),
  `rel[].rapporto_id` (razza); una bozza di prima (`type`, `method`, `env`, `rel[].rel`) vale per nome o altro nome.
  D461–D463 (revisione 0106): `drop_kinds`, `metamagic`, `zones`, `ley_lines`, `favor` vengono dalle
  tabelle di nomi del catalogo (stessa forma); `magia_regole` = {lancio_divisore, combinazione_tempo, ricarica_divisore,
  ricarica_minima, zona_sintonia}, i numeri delle regole che i testi d'aiuto della Forgia della magia citano;
  `mech.turno_secondi` = la durata di un turno (la regola `turno_secondi`). `GET /api/rules` → `power_ranks` dalla
  tabella `gradi_di_potere`. Le regole nuove (`turno_secondi`, `motore_*`, `abilita_x_predefinito`,
  `abilita_usi_per_ricarica`) sono in `GET /api/regole` e si cambiano con `PUT /api/regole/{chiave}`.
- `GET /api/forge/library[?kind=ForgeKind]` → `ForgeEntry[]` (ordine di creazione). Ogni voce esce **come si mostra**:
  con i nomi letti in quel momento dal catalogo (vedi `ForgeEntry` più sotto).
- `POST /api/forge/preview` `{kind, draft}` → `{kind, steps: [str], first_bad: int, computed: {...}}`.
  `draft` è la bozza libera del wizard (campi del modulo, vedi `frontend/src/forge/*.tsx`); `steps` ha un messaggio per passo
  (`""` = passo valido), `first_bad` il primo passo non valido (−1 = tutto valido); `computed` i valori dell'anteprima calcolati dal server
  (gradi della skill, statistiche di un PG di livello 1 della razza, variazioni del titolo sul PG, creature, difficoltà stimata, EXP per PG,
  livelli/costo/backlash/danno dell'incantesimo, potenza del miracolo, requisiti sul PG…). Non salva niente.
- `POST /api/forge/entries` `{kind, draft}` → 201 `{entry: ForgeEntry, messages: [str]}`; 422 con il primo passo non valido
  Passo 7a: una skill, un incantesimo o un miracolo diventano anche una definizione del catalogo delle abilità
  (`entry.abilita_id`, e una riga in più in `messages`); un nome già nel catalogo per quel tipo ferma il wizard al
  passo del nome. Passo 7b: assegnare una skill, un incantesimo o un miracolo dà al PG quella definizione
  (nasce la sua istanza, vedi «Abilità dei personaggi»); sulla scheda non si scrive più nessuna copia.
  (`"Passo 3 (Gradi): riga 1: manca il valore del Grado III."`). Se la bozza assegna un PG (`charId`) il PG viene modificato:
  - skill: il PG riceve la definizione del catalogo (Grado I · 0%), in `Character.abilita`;
  - titolo (passo 9): il titolo nasce nel catalogo dei titoli (`entry.titolo_id`; bonus → modificatori `somma`, rarità →
    chiave) e il PG lo riceve (`Character.titoli`); con `prev` = un titolo del catalogo che il PG possiede, l'**evoluzione
    lo sostituisce** (lo toglie). Un nome già nel catalogo dei titoli ferma il wizard al passo del nome. Assegnare più
    tardi una voce della libreria = dare quel titolo; una voce di prima riceve il suo titolo in quel momento;
  - incantesimo (`assign`, origine grimorio o pratica) e miracolo (`assign`): il PG riceve la definizione del catalogo (Grado I · 1%);
    le sfere mancanti di un incantesimo richiedono `force: true`; un miracolo non ha requisiti (D16).
  - oggetto (`kind: "items"`, oggetti pacchetto C): nasce una **definizione del catalogo degli oggetti** (`app/oggetti.crea`,
    `entry.oggetto_id`; nome e riepilogo della voce si leggono dal catalogo quando si mostra). Bozza: `name` (basta questo, D6),
    `desc`, `alias` (testo separato da virgole), `categorie: [id]`, `slot: [[slot]]` (alternative; quelle vuote non contano),
    `livello`, `requisiti: [{statistica_id, valore}]` (righe vuote ignorate), `valore`, `peso`, `durabilita`, `impilabile`,
    `assignTo` (id del PG, facoltativo), `qty`. Passi: Identità (nome unico nel catalogo degli oggetti, anche fra gli altri
    nomi; categorie esistenti e non archiviate), Slot e requisiti, Valore/peso/durabilità (vuoto = non definito), Assegna
    (PG esistente; quantità ≥ 1, al più 100 copie se non si impila). Con `assignTo` il PG riceve `qty` copie nella borsa
    (`oggetti.dai`). `items` non è fra gli `assignable`: le copie dopo si danno con `/api/oggetti/dai`. `meta.oggetti` =
    `{categorie: [{id, nome, genitori, archiviata}], slot: SlotDef[], statistiche: [{id, codice, nome}], quantita_max, copie_max}`;
  - PNG: crea anche il PNG nell'archivio (`/api/npcs`, `entry.npc_id`); i campi in più (personalità, background, combattimento) restano in `entry.data.npc`.
- `DELETE /api/forge/entries/{id}` → 204. Toglie la voce dalla libreria; non annulla assegnazioni né cancella il PNG,
  e non tocca il catalogo delle abilità.
- `POST /api/forge/drop-profile` `{creatures: [{name, level, rarity, size, count}], kind?: "Avaro"|"Normale"|"Generoso"|"Tesoro", seed?: int}` → `DropProfile`.
  Profilo di drop generato al momento: tabella d100 (soglie del tipo di profilo, rarità a partire dalla creatura più rara), un tiro per creatura (max 6),
  monete (Corone = numero × grado² / 4 ±50%, più 0–19 Scellini) e materiali. Senza `seed` è casuale.
- `POST /api/forge/drop-roll` `{profile: DropProfile, seed?: int}` → `{rolls: [{d100, what, rarity}], text}` («Tira il bottino»: `text` va nel bottino deciso dal Master).
- `POST /api/forge/party/rest` `{char_ids?: int[] (max 200), portatori?: [{tipo, id}], secondi?: int (1–31.622.400)}` →
  `{rested: [{tipo, id, name}], secondi, contesto: {id, nome}, personaggi: [...]}`: **riposo (D56)**; con
  `muove_orologio: false` (D268) l'orologio della campagna resta dov'è, altrimenti avanza della durata del riposo. Per i portatori
  scelti (senza indicarli, i membri del gruppo, PG, PNG e creature: D125; tutti i PG se nessun gruppo ha membri)
  **passa il tempo** nel contesto del riposo, per `secondi` (senza, la durata proposta dal catalogo: 8 ore). È
  `POST /api/tempo/avanza` in quel contesto: le risorse si rigenerano con le regole del riposo (seed: un ottavo del
  massimo ogni ora), gli status scalano e a zero scadono, danni e cure a turno agiscono, le ricariche scalano. Poi si
  tolgono gli status la cui definizione ha il flag `rimosso_dal_riposo` (proprio o ereditato); gli altri restano.
  Il turno della plancia torna a 1 e l'esito della morte sparisce. `personaggi` ha la forma di `/api/tempo/avanza`,
  più `tolti` (i nomi degli status tolti dal riposo). Ogni PG ha una riga nel registro del combattimento («Riposo di
  8 h: HP +2.511, MP +796, status terminati: Stordito, tolti dal riposo: Fatica.»), che non nomina gli status
  nascosti. Non riporta più le risorse al massimo per conto suo, e `clear_effects` non esiste più (422).
  404 se un id non esiste; 409 se nessun contesto è quello del riposo; 422 come `/api/tempo/avanza`.
- `GET /api/forge/encounters/{id}/exp?mode=intera|divisa` → `{mode, party: int, rows: ExpRow[]}`: anteprima della chiusura.
- `POST /api/forge/encounters/{id}/close` `{mode: "intera"|"divisa"}` → `{entry, results: ExpRow[], messages}`; 409 se già chiuso.
  Assegna l'EXP a ogni PG che partecipa e applica i level up (come `POST /characters/{id}/level-up`: +1 a ogni statistica e 10 punti liberi
  per livello, riga nel registro di combattimento). `entry.closed = {mode, at, session, results, text}`.

- `GET /api/forge/entries/{id}/assign-preview?char_id=` → `AssignPreview`: cosa succede assegnando una voce già salvata
  (`titles`, `items`, `skills`, `spells`, `miracles`) al PG: `{error, issues, replaces, lines: [{code, missing, delta, before, after, total_before, total_after}], unmet}`.
  `error` blocca (titolo già posseduto o incompatibile, abilità del catalogo che il PG conosce già, incantesimo improvvisato); `issues` richiedono `force`
  (le sfere mancanti di un incantesimo; un miracolo non ne ha mai); `lines` = variazioni della colonna «Titoli» (con l'evoluzione che toglie il precedente);
  `unmet` = requisiti dell'oggetto non soddisfatti (l'oggetto va comunque nella borsa).
- `POST /api/forge/entries/{id}/assign` `{char_id, force?}` → `{entry, messages}`; 422 con `error` o con il primo avviso senza `force`.
  Stesse regole del wizard; l'assegnazione si aggiunge a `entry.data.assignments` `[{char_id, name, at, session, forced}]`.
  Una skill, un incantesimo o un miracolo salvati prima che esistesse il catalogo ci entrano adesso (`entry.abilita_id`):
  vale la definizione dello stesso tipo con quel nome, se c'è.
- `POST /api/forge/encounters/{id}/live` `{action: "start"|"stop"|"next_turn"}` → `{entry, message, personaggi}` (D234–D237).
  `start` («Avvia») lo mette in corso e sospende l'altro in corso; la prima volta nasce un esemplare salvato per ogni
  creatura delle righe («2 Lupo» → Lupo A, Lupo B: `creatura_istanza.incontro_id`), con la vita della riga; alla
  ripresa gli esemplari sono quelli di prima, con le loro ferite. `stop` lo sospende: i suoi esemplari lasciano la lista
  delle entità. `next_turn` («Turno successivo») fa passare 6 secondi nel contesto del turno di scontro, con
  l'operazione unica del tempo, per i PG del gruppo dell'incontro e i suoi esemplari vivi: `personaggi` come in
  `POST /api/tempo/avanza`, e una riga nel registro di ogni PG. Stato in `entry.data.live = {active, turn}`.
  409 se l'incontro è chiuso o non è in corso, se c'è uno scontro aperto da questo incontro (`next_turn`: i turni li
  conta lo scontro) o se nel catalogo non c'è il contesto del turno di scontro. **Spariscono** `damage` e `heal` (la
  Vita per riga, numero × Vita): un colpo si dà con il gesto, un numero con la rettifica (422 come ogni azione ignota).
  La chiusura lo ferma: gli esemplari restano salvati come storia e non sono più entità del tavolo.
- `GET /api/forge/board` → dati della **Plancia di comando** del Master in una chiamata: `{campaign, party: [{id, name, classe, owner_name,
  level, exp_pct, power_rank, resources, maxes, dead, status: [{id, nome, polarita, durata_s, turni, stack, visibile}]}], npcs, encounters: [ForgeEntry + {live, creatures: [{name, count, rarity,
  level}], esemplari: [{id, nome, specie, livello, viva, hp, hp_max, risorse: [{id, codice, cur, max}]}]}] (non chiusi;
  `esemplari` vuoto prima dell'«Avvia», D234), active_encounter_id, library (voci assegnabili), counts: {ForgeKind: n}, log: [{at, text, entry_id, kind}]}`.
  `log` = registro della sessione corrente (creazioni, assegnazioni, turni, chiusure: `entry.data.events`), dal più recente.

```
ForgeEntry = {id, kind: ForgeKind, name, summary, data: {...voce del wizard}, assigned_to: int|null, assigned_name: str|null,
              npc_id: int|null, abilita_id: int|null, titolo_id, classe_id, razza_id: int|null,
              oggetto_id: int|null (solo `items`: la definizione del catalogo degli oggetti, da `data.oggetto_id`), closed: {mode, at, session, results: ExpRow[], text}|null,
              session: int, created_at: str}
DropProfile = {kind, text, top: rarità, rows: [{from, to, what, rarity}], rolls, corone, scellini, mats: [{name, qty, rarity}]}
ExpRow = {id, name, level, exp_pct, full: num, pct: num, after_level, after_exp, ups}
```
**`ForgeEntry` e il catalogo** (revisione 0016, [AUDIT_7.md](migrazione/archivio/AUDIT_7.md)). `abilita_id` = la definizione del
catalogo di una skill, di un incantesimo o di un miracolo (colonna con foreign key; `null` per gli altri tipi e per una
voce scritta prima del catalogo). `assigned_to` e `npc_id` hanno la loro foreign key: se il PG o il PNG viene eliminato
tornano `null`. Una voce con `abilita_id` **non salva** ciò che è della definizione: la risposta lo legge dal catalogo
ogni volta, quindi una modifica fatta da Mondo → Abilità o Mondo → Catalogo si vede subito. Nella risposta:
- `name`, `data.name`, `data.effect` = nome e descrizione della definizione; `data.mech` = la sua meccanica, con i nomi;
- `summary` = il riepilogo composto in quel momento;
- miracolo: `data.dio_id`, `data.god` e `data.domain` (i nomi di adesso), `data.potenza_a`, `data.potenza_b`;
- incantesimo: `data.spheres: [{sfera_id, sphere (il codice), role, traverso}]`, le sfere della definizione;
- skill: `data.categoria_id`, `data.categoria` (il nome);
- `data.assignments: [{char_id, name, at, session, forced?}]`: `name` è il nome che il PG ha adesso («PG eliminato» se non
  esiste più). Nel database resta solo `char_id`.
`data` non contiene più `abilita_id`.

Regole usate (tutte nel backend):
- **EXP** (Progressione, Sezione 2): pari livello 2%, ±1 punto per livello di differenza (0–10%), dal livello 10 metà, dal 50 un quarto;
  poi **× grado³ della rarità** della creatura (Non Comune ×8, Raro ×27 … Divino ×512) × numero di creature. «Intera»: ogni PG prende la sua EXP
  (calcolata sul suo livello alla chiusura); «divisa»: la sua EXP ÷ numero di PG che partecipano. Ogni 100% è un livello.
- **Creature** (Combat): Danno = (10 + L×6) × grado³; Vita = (40 + L×20) × grado³ × taglia (Fragile ×0,5, Normale ×1, Robusta ×1,5).
- **Difficoltà**: la decide il Master (`masterDiff`); la stima (proposta) è (ΣVita × ΣDanno creature) / (ΣVita × ΣDanno gruppo).
- **Skill**: un valore per ognuno dei 10 Gradi per ogni riga «cosa migliora» (nessuna formula unica).
- **Razze**: statistiche e talenti razziali liberi (qualsiasi statistica, anche negativa, nessun limite).
- **Incantesimi**: Mana 10 × L × (L+1), lancio ⌈L/3⌉ turni, ricarica ⌈L/2⌉, backlash L×2 + fattori, danno 15–30 × efficacia × molt. magico × composizione.
  D395: `computed.costo_grado` = `{livello, valore}` (il Mana che il PG paga, sul grado; null senza PG); `computed.backlash.effetto` = l'esito della fascia stimata.
- **Miracoli** (D16, D27): potenza `a + b × Fede`, con `a` e `b` scritti nel wizard (`potenzaA`, `potenzaB`, senza valori
  suggeriti); Mana suggerito 12,5 × L × (L+1), 0 = nessun costo. Nessuna Fede richiesta, nessun favore richiesto, nessun
  controllo sulla classe. `computed.power` = `{a, b, definita, anteprima: [{fede, valore}], valore}` (`valore` con la
  Fede del PG scelto); `computed.issues` è sempre vuoto. La voce salvata porta `potenza_a`, `potenza_b`.

## Tavolo: tiri d100 e richieste del Master
Plancia del giocatore e parte «tavolo» della plancia del Master (porting di `mockup/screens/plancia.js`). Rotte in `backend/app/routers/table.py`.
Il d100 sono due d10, decine (0–9 → 00–90) e unità (0–9); **00 + 0 = 100**. **Il risultato lo genera il server** con `secrets.randbelow(10)`
(crittografico): il client chiede il tiro, riceve `tens/units/natural/total` e anima i dadi fino a quei valori. Il tiro somma i modificatori
allegati e l'esito lo legge il Master.

**Critici (regola decisa dal Master).** Prima di tirare il giocatore dichiara `call`: `"sopra"` o `"sotto"`. Conta il **naturale**, non il totale:

| `call` | supercritico | critico | resto |
|---|---|---|---|
| `"sopra"` | 100 | 91–99 | null |
| `"sotto"` | 1 | 2–9 | null |

Un 100 dichiarato «sotto» o un 1 dichiarato «sopra» non è critico. Il server calcola `crit` (`null` | `"critico"` | `"supercritico"`) e lo salva
col tiro; il client non lo invia.

- `POST /api/table/characters/{id}/rolls` `{call: "sopra"|"sotto", reason?: str ≤120, mods?: Mod[] (max 30), request_id?: int}` → 201 `Roll`.
  Passo 7c: `Mod.kind` = `"Abilità"` | `"Titolo"` | `"Talento"` | `"Fortuna"`. Un'abilità si allega con `istanza_id` (un nodo, salvato in `roll_nodo`); nella risposta porta `name` e `grado` letti dal catalogo. `"Skill"` e `"Skill attiva"` → 422.
  Passo 9: un `"Titolo"` si allega con `titolo_id`, un titolo del catalogo che il PG possiede (salvato in `roll_titolo`); nella risposta porta `name` letto dal catalogo. Un titolo scritto sulla scheda non si allega più.
  Passo 10: un `"Talento"` si allega con `talento_id`, un talento del catalogo che il PG possiede (salvato in `roll_talento`); nella risposta porta `name` letto dal catalogo. Un talento scritto sulla scheda non si allega più, e nessun talento è riconosciuto dal nome. Solo `"Fortuna"` si indica con `name`: è un valore derivato, non un'entità.
  `call` è **obbligatorio** (422 se manca o non è uno dei due valori), anche quando tira il Master per conto del PG.
  Player solo sui propri PG (404 altrimenti), master su tutti. Ogni `Mod` è validato (422 con messaggio): `kind` tra
  `"Abilità"|"Titolo"|"Talento"|"Fortuna"`, con l'id che quel tipo richiede (`istanza_id`, `titolo_id`, `talento_id`);
  per `Fortuna` `name` è solo `"Bonus Fortuna sui tiri"` e solo se il PG ha la derivata `bonusFortuna`), `mod` intero tra −999 e 999,
  `text` facoltativo ≤300. Il server calcola `natural` e `total = natural + Σ mod`. Se `request_id` è una richiesta **aperta di quel PG**
  diventa `risolta` con `roll_id`; altrimenti viene ignorata (`Roll.request_id` null).
- `POST /api/table/rolls` `{reason?: str, call?: "sopra"|"sotto", secret?: bool}` → 201 `Roll` (solo master; `char_id` null, `by` "master",
  nessun allegato). `call` facoltativo: senza dichiarazione `crit` è sempre null.
- `GET /api/table/rolls[?char_id=&limit=50]` → `Roll[]` dal più recente (`limit` 1–200). Player: solo i tiri dei suoi PG, mai i segreti
  (né i tiri del Master); master: tutti, segreti compresi.
- `POST /api/table/requests` `{char_id, what: str 2–80, note?: str ≤200}` → 201 `RollRequest` (solo master; 404 PG inesistente).
- `GET /api/table/requests[?status=aperta|risolta&limit=50]` → `RollRequest[]` dalla più recente. Player: quelle dei suoi PG; master: tutte.
- D504: `GET /api/table/campagna` → `{nome}` (ogni utente autenticato): il nome della campagna per l'intestazione.
- D726: `PATCH /api/table/campagna` `{nome?, mondo?}` (Master): un campo assente resta com'è; `nome` vuoto → 422.
  Ogni `Roll` porta `ora_gioco` (revisione 0120): l'ora del mondo del tiro (il presente del PG; l'orologio per il
  Master), null per i tiri di prima.
- `DELETE /api/table/requests/{id}` → 204 (solo master): annulla la richiesta (la elimina; l'eventuale tiro di risposta resta nel registro).

```
Mod = {kind, name, mod: int, text: str}
Roll = {id, char_id: int|null, char_name: str ("Master" se char_id null), by: "giocatore"|"master", author_id, author_name,
        reason, tens: 0–9, units: 0–9, natural: 1–100, mods: Mod[], total: int, call: "sopra"|"sotto"|null,
        crit: "critico"|"supercritico"|null, secret: bool, request_id: int|null, created_at: ISO}
RollRequest = {id, char_id, char_name, what, note, status: "aperta"|"risolta", roll_id: int|null,
               roll_total: int|null, roll_natural: int|null, roll_crit: "critico"|"supercritico"|null, created_at: ISO}
```
Il frontend aggiorna tiri e richieste ogni 5 s solo con la pagina visibile (polling leggero), così Master e giocatori si vedono a vicenda.

**D499 (revisione 0117): soglia, esito, rettifiche, oggetti e valori della scheda.**
- `POST /api/table/requests` accetta anche `soglia?: int` e `call?: "sopra"|"sotto"`; il tiro di risposta copia la soglia, e se la
  richiesta ha `call` il tiro deve dichiarare lo stesso (422).
- `Mod.kind` accetta anche `"Oggetto"` (con `istanza_id` = una copia che il PG possiede, salvata in `roll_oggetto`; nella risposta
  `name` e `oggetto_id` dal catalogo) e `"Derivata"` (con `key` = un valore derivato della scheda; nella risposta `name` = l'etichetta).
- `POST /api/table/rolls/{id}/rettifiche` `{mod?: int, soglia?: int, motivo: str 2–200}` → 201 `Roll` (solo master; 422 se né `mod`
  né `soglia`).
- `Roll` aggiunge `soglia: int|null`, `rettifiche: [{id, mod, soglia, motivo, at}]`, `totale_finale`, `soglia_finale`,
  `esito: {riuscito, margine}|null` (null senza soglia o senza dichiarazione). `RollRequest` aggiunge `soglia`, `call`, `roll_esito`.

## Offerte (`/api/offerte`, D500, revisione 0118)

Chi offre (un PG o un PNG) dà e chiede oggetti per definizione e quantità e, il Master, una missione da prendere. Per un PNG decide il
Master. Rotte in `backend/app/routers/offerte.py`, regole in `app/offerte.py`.
- `POST /api/offerte` `{da: {tipo: "pg"|"npc", id}, a: {tipo, id}, voci: [{lato: "dai"|"chiedi", oggetto_id, quantita ≥1, dal_catalogo?}] (≤20),
  missione_id?, nota? ≤300}` → 201 `Offerta`. Il giocatore offre solo a nome dei suoi PG (403), ai PNG nella mappa dei legami del suo PG
  (404 altrimenti), senza `dal_catalogo` né missione. Offrire ciò che non si ha → 422.
- `GET /api/offerte[?pg_id=&stato=&limit=50]` → `Offerta[]` dalla più recente (il giocatore: quelle fatte o ricevute dai suoi PG).
- `POST /api/offerte/{id}` `{esito: "accetta"|"rifiuta"|"ritira"}` → `Offerta & {note}`. Accetta e rifiuta chi decide per il destinatario,
  ritira chi decide per chi offre (403 altrimenti); un'offerta non aperta → 422. Accettando passa tutto o niente (422 se manca qualcosa).
- `GET /api/offerte/destinatari[?pg_id=]` → `{pg, npc, valute}`.

```
Offerta = {id, da: {tipo, id, nome}, a: {tipo, id, nome}, voci: [{id, lato, oggetto_id, nome, quantita, dal_catalogo, valore}],
           missione: {id, titolo}|null, nota, stato: "aperta"|"accettata"|"rifiutata"|"ritirata", creata_at, decisa_at,
           partecipazione_id, puoi: {decidere, ritirare}}
```

## Il lato del Master (D502)

- `POST /api/scontri/{id}/combattenti/{cid}/status` (solo Master) `{version, status, durata_s?, perenne?, stack?,
  valore?, chiave?, visibile?, blocco?, origine?}` → lo scontro. Mette uno status al portatore del combattente (PG, PNG
  o esemplare di creatura) con le stesse regole di `POST /api/status/portatori/{tipo}/{pid}` (`applica_a`); lo stato
  si rilegge, la versione avanza, il registro lo dice (la riga di uno status nascosto è solo del Master). 409 scontro
  chiuso o versione vecchia, 404 combattente, 422 status sconosciuto o combattente senza portatore salvato
  (un'evocazione, un bersaglio «a voce»).
- `GET /api/characters/{id}/exp?quanta=N` (solo Master) → `{quanta, livello_prima, exp_pct_prima, livello_dopo,
  exp_pct_dopo, livelli_guadagnati}`: anteprima con `rules.gain_exp`, non scrive. `POST /api/characters/{id}/exp`
  `{quanta: int 1–100000 (% di livello), motivo?: str ≤200}` → gli stessi campi più `riga` e `scheda`: applica come la
  chiusura dello scontro (`ricompense.dai_exp`, level up, risorse piene, riga `Ricompensa` e registro). 422 per
  quantità ≤ 0: il campo assoluto «EXP % (correzione)» resta per le correzioni.
- `PUT /api/forge/entries/{id}` `{kind, draft}` (solo Master) → `{entry}`: riscrive un incontro della libreria con la
  bozza validata come `POST /entries`; id, sessione, data e storia restano. 422 bozza non valida, tipo diverso o voce
  che non è un incontro (le altre si modificano dal loro catalogo); 409 incontro avviato, sospeso, chiuso o con
  esemplari. `GET /api/forge/meta` ha `gruppo`: gli id dei PG del gruppo o al tavolo, per «Tutto il gruppo».
- La stima della difficoltà dell'incontro (`difficulty` nell'anteprima) pesa il danno di ogni lato con la probabilità
  di colpire l'altro (`rules.soglia_colpire`, la stessa del motore): ha `c_att`, `p_att` e `colpire: {gruppo,
  creature}`; ogni PG in `powers` ha `precisione` ed `evasione`.

## Lo scontro dopo il tavolo (D506, revisione 0121)

- `POST /api/scontri/{id}/azione` e `POST /api/scontri/{id}/anteprima` accettano `stordire: bool` (falso di serie):
  il colpo che porterebbe un bersaglio a 0 Vita lo lascia a 0, vivo, con lo status di base «Privo di sensi» (flag
  `privo_di_sensi`, `salta_turno`, `termina_con_scontro`), fino alla fine dello scontro o finché il Master lo toglie.
  Vale per ogni abilità (armi e incantesimi), non su sé stessi; se lo status non si può mettere il colpo abbatte come
  sempre. Nella finestra di reazione la scelta resta per il colpo che riparte.
- L'anteprima ha `colpire: {cid: soglia}`: per bersaglio la probabilità di colpirlo (la soglia del d100,
  `rules.soglia_colpire`), per tutti, sempre accanto al danno.
- Chi non vede i numeri della vita di un combattente (visione, D354) ha, oltre a `stato_vita`, `vita_pct`: la barra a
  occhio, il mezzo della fascia (100 a vita piena, 0 a 0 HP). Anche nei bersagli di `GET /api/gesto/entita`. I
  numeri si vedono solo con la rivelazione del Master o con un'abilità di visione.
- **`GET /api/talenti-livello`** (solo Master, D570) → `{livelli: [{livello, rarita_id, rarita}], rarita: [{id, nome}]}`:
  la scala dei talenti, a quali livelli ne spetta uno e di quale rarità.
- **`PUT /api/talenti-livello`** (solo Master) `{livelli: [{livello ≥ 1, rarita_id}]}` (da 1 a 200) → come il GET. La
  riscrive tutta insieme; 422 se un livello si ripete o una rarità non c'è.
- **`GET /api/fasce-vita`** (solo Master) → `{fasce: [{id, nome, soglia}]}` dalla più alta. Una fascia vale sopra la
  sua soglia (% della vita massima); quella a 100 a vita piena; a 0 HP si è «Inerme». Seme: Illeso 100, Ferito 50
  (la vecchia regola `stato_grave_sotto`, che non c'è più), Gravemente ferito 0.
- **`PUT /api/fasce-vita`** (solo Master) `{fasce: [{nome 1–60, soglia 0–100}]}` (da 2 a 12) → come il GET. Le riscrive
  tutte; 422 con il motivo se una soglia si ripete o mancano lo 0 o il 100.
- Ogni abilità di un combattente ha `oggetto: bool`: è l'uso di un oggetto (si fa dal comando «Oggetti»).
- `PATCH /api/catalogo/oggetti/{id}/comportamenti`: `uso` accetta `valore: float 0–1e9 | null` (il numero fisso al posto
  delle formule di danno, cura, scudo, risorsa e status dell'abilità: «cura 80»; vuoto = le formule) e `costo: bool`
  (falso di serie: l'uso costa l'azione e la copia se consuma, non il Mana; vero = paga i costi dell'abilità). Le
  letture dell'uso hanno `valore` e `costo`. 422 per un numero negativo.
- `GET /api/scontri/{id}/ricompense`: ogni nemico ha `privo_di_sensi` ed `esito` (`abbattuto`, `catturato` = privo di
  sensi alla chiusura, `fuggito`, null = ancora in piedi); chi ha un esito conta di serie. `POST` accetta
  `nemici: [{cid, inerme?, esito?}]` con `esito` fra `abbattuto`, `catturato`, `arreso`, `fuggito` (422 altrimenti):
  catturato e arreso valgono come abbattuto, fuggito vale `exp_fuggiti_fattore` (seme 0: niente EXP). Il bottino
  comprende le borse dei catturati.
- `GET /api/regole`: ogni regola ha `gruppo` (`"bilanciamento"` per i numeri della scheda «Bilanciamento», altrimenti
  null). La regola nuova `esponente_rarita` (seme 3): `PUT /api/regole/esponente_rarita` riscrive `molt_creatura` di
  tutta la scala delle rarità (grado ^ esponente).

## Diario dell'avventuriero (`/api/journal`, ogni utente)

Visibilità `privato` (solo l'autore, nemmeno il Master) o `gruppo` (tutti). Solo l'autore modifica; il Master elimina le pagine del gruppo.
- `GET /api/journal?scope=tutto|miei|gruppo&char_id&tag&q&limit≤200&offset` → `{total, tags, items: JournalEntry[]}` (fissate prima, poi dalla più recente).
- `GET /api/journal/attachables?char_id` → `{roll, item, title, skill, talent, quest, png}`: candidati da allegare (tiri non segreti del PG, scheda, le missioni che il PG conosce).
  `quest` → l'id della **missione** (D255), fra quelle che il PG della pagina conosce (senza PG: quelle che conosce uno dei PG dell'autore; il Master: tutte), con `label` = titolo, `rarity` = nome della rarità, `detail` = «Livello consigliato · descrizione». Un allegato `quest` già salvato (anche una quest per nome di prima) resta com'era.
  Titoli, abilità e talenti sono **quelli del catalogo che il PG possiede**, indicati per id (passo 10, D107). `ref` è un id scritto come testo:
  `item` → l'id dell'**istanza** dell'oggetto (`Character.oggetti[].id`, revisione 0049), con `detail` = «×quantità · descrizione»;
  `title` → l'id del titolo (`titolo_id`); `talent` → l'id del talento (`talento_id`); `skill` → l'id dell'**istanza** dell'abilità (`pg_abilita`, lo stesso `id` di `Character.abilita[]`), con `detail` = «tipo · Grado a cui la usa · descrizione». Un nome come `ref` → 422. L'allegato resta un'istantanea.
- `POST /api/journal` `{title ≤120, body ≤20000, tags ≤8, char_id?, visibility, pinned, attachments ≤12: [{kind, ref}], ora_gioco?}` → 201 `JournalEntry`.
  D389: `ora_gioco` è la data di gioco della pagina (senza: l'ora di adesso; l'autore la cambia con `PATCH`); `JournalEntry` ha `ora_gioco` e `data_gioco` (letta nei calendari), null per le pagine di prima.
  Gli allegati li risolve il server in istantanee `{kind, ref, label, detail, rarity}`: 422 se l'elemento non c'è o non è dell'utente;
  un tiro segreto solo su pagina privata. Max `JOURNAL_MAX_ENTRIES` (1000) pagine per utente.
- `PATCH /api/journal/{id}` (autore) stessi campi + `version`: 409 se cambiata nel frattempo. `DELETE /api/journal/{id}` → 204.
  Un allegato `title`, `skill` o `talent` già salvato sulla pagina e rimandato con lo stesso `{kind, ref}` resta com'era anche se il PG non lo possiede più (o se era scritto per nome, prima di D107): è una fotografia. Aggiungerne uno che non si possiede → 422.

## Mappa dei legami (`/api/legami`, ogni utente)

Frecce con un tipo e una nota fra PG (`pg:<id>`), PNG (`png:<id>`), persone scritte a mano (`per:<id>`), organizzazioni e
regni (`org:<id>`, D496) e possedimenti (`pos:<id>`, D496), alla «relationship
map» di Vampire. Tipi: famiglia, amore, amicizia, alleanza, mentore (positivi; «da» è il mentore di «a») · conoscenza, lavoro (neutri) · debito, rivalita (tesi) ·
ostilita, paura (negativi). Pagina: Diario → Legami (giocatore), Mondo → Legami (Master).
- Ogni giocatore compone la mappa del suo PG (`char_id`); il Master scrive legami suoi (`char_id` null) e vede tutto.
- **Un legame è di chi lo prova** (D370): ogni legame nasce `nessuno`, cioè lo vedono solo chi l'ha scritto e il Master,
  anche quando punta al PG di un altro giocatore. Solo il Master lo rivela a PG scelti: `visibilita` `nessuno` | `alcuni`
  (`visibile_a`: id dei PG), anche sui legami dei giocatori (dal giocatore → 403). `tutti` non esiste più (422).
- Un giocatore collega PG qualsiasi, i PNG che già conosce (compaiono in un legame che vede, o il suo PG li ha incontrati, D586) e le persone che ha scritto lui.
  Una persona collegata dal Master a un PNG resta, per il giocatore, un nodo a sé col nome che le ha dato lui: chiave, nome e
  legami del PNG non trapelano (il PNG non diventa «conosciuto»). Il Master la vede fusa nel PNG (`alias` sul nodo).
- `GET /api/legami?char_id` (giocatore) · `GET /api/legami[?come=<pg>]` (Master; `come` = anteprima di sola lettura di quel PG)
  → `{vista, pg, anteprima, tipi, nodi, legami, scelte, pg_tutti, png_tutti, da_collegare, chiave_disposizione, disposizione}`.
  Ogni legame porta `segreto` solo se chi guarda lo conosce (Master, o PG in `rivelato_a`, con `scoperto: true`).
- `POST /api/legami` `{char_id (giocatore; Master: facoltativo, scrive nella mappa di quel PG — serve ad «Annulla»), da, a, tipo,
  nota ≤300, reciproco, visibilita? e visibile_a? (solo Master)}` → 201. 409 se lo stesso legame c'è già nella stessa mappa;
  422 per capi inesistenti/uguali, PNG non conosciuto (stesso messaggio: niente indovinelli sugli id) o «alcuni» senza nessun
  PG. Al più 200 legami per PG e 2000 del Master.
- `PATCH /api/legami/{id}` (autore o Master) stessi campi + `version` (409 se cambiato). `DELETE` → 204 (toglie anche il segreto).
- `GET /api/legami/gettoni?keys=png:1,png:4[&char_id][&come]` → `{"png:1": "<data URL>", …}`: le immagini dei gettoni dei PNG chiesti (al più 60). Il giocatore riceve solo quelli dei PNG nella mappa del suo PG; un PNG senza ritratto non compare.
- `PUT /api/legami/disposizione` `{vista, pos: {"png:3": {x, y}, …}}` → 204: dove l'utente ha trascinato i nodi, per sé e per
  quella vista (`master`, `come:<pg>`, `pg:<pg>`, la `chiave_disposizione` della mappa). `pos` vuoto = rimetti in ordine.
- **Gli incontri** (D586, solo Master): `GET /api/legami/incontri?npc_id` → `[{id, pg_id, pg, npc_id, ora, modo, come}]`, i PG
  che hanno incontrato il PNG (`modo`: `scontro`, `gesto`, `presentato`; `ora` = l'ora di gioco del PG). `POST /api/legami/incontri`
  `{npc_id, pg: [id]}` → 201, «Presenta»; chi l'aveva già incontrato resta com'è. `DELETE /api/legami/incontri/{id}` lo toglie.
  Tutte ritornano l'elenco del PNG. Scontri e gesti li segnano da soli. Nella mappa del PG il PNG è un nodo senza frecce.
- **Le personalità di un PNG** (D589, D590, revisione 0146; solo Master): `POST /api/png/schede/{id}/personalita` `{nome, ruolo?}`
  ne aggiunge una nuova, `{npc_id}` fa di un PNG che c'è già una personalità di questo → 201; `DELETE` sulla stessa rotta, con
  l'id della personalità, la separa. `PUT /api/png/schede/{id}/in-scena` la mette in scena. `PUT /api/png/schede/{id}/identita`
  `{pg_id, npc_ids}`: quel PG sa che sono la stessa persona (due o più; vuoto = non lo sa più). Al Master ogni PNG porta
  `personalita` = `{corpo, in_scena_id, tutte, sanno}` o null. Nella mappa di chi lo sa le personalità sono un nodo solo, con
  `personalita: [{id, nome}]`. In uno scontro chi gioca riceve sempre l'id della personalità in scena.
- **I ricordi** (D587, revisione 0145): `GET /api/ricordi?tipo=pg|npc&id=[&su_tipo=&su_id=]` → `[{id, su: {tipo, id}|null, nome,
  campo, campo_nome, testo, ora, vista_fino, saputo, fonte, come, scontro, da, archivio, si_racconta, catena?}]`, dal più recente;
  `su` è vuoto se la cosa non c'è più, o se la si sa da altri (`saputo` = quando; D591). `catena` solo al Master. Il giocatore legge quelli dei suoi PG, il Master anche quelli dei PNG. `DELETE /api/ricordi/{id}` (Master) → 204.
  Nascono da soli: alla chiusura di uno scontro, con un gesto, con una rivelazione del Master. Il registro di uno scontro e
  il racconto della sessione danno al giocatore i nomi e i gradi di allora (D588).
- **Raccontare** (D591, revisione 0147): `GET /api/ricordi/ascoltatori?tipo=&id=` → `[{tipo: pg|npc|organizzazione, id, nome}]`, a chi
  può raccontare quel PG (o, per il Master, quel PNG). `POST /api/ricordi/{id}/racconta` `{da: {tipo, id}, a: {tipo, id}, nome?, testo?,
  ora?}` → 204: nasce un ricordo di chi ascolta, con ciò che è stato cambiato; a un'organizzazione, una voce del suo archivio.
  404 se `a` non è fra gli ascoltatori; 422 per una missione (D267) o un racconto vuoto.
- **Una notizia del Master** (D592): `POST /api/ricordi/notizie` `{a, dato: {tipo, id}, campo?, grado?, da?, testo?, ora?}` → 204. Senza
  `testo`, com'è adesso al grado chiesto (1–4). Non dà nessun permesso.
- **Ciò di cui si sa solo che c'è** (D596, revisione 0148): `GET /api/ricordi/esistenze?tipo=&id=` → `[{id, testo}]`, con chi o che cosa
  riguarda e mai il contenuto. Un legame che il PG vede dice `segreto_ignoto: true` se sa che dietro c'è un segreto.
- **I luoghi** (D595, revisione 0148): `GET /api/luoghi?tipo=pg|npc&id=` → `[{id|null, nome, voci: [{campo, campo_nome, testo, ora,
  adesso, saputo, come, da}]}]`: ciò che vede adesso (`adesso`), ha visto o gli hanno detto (`saputo`); `id` null = ne ha solo sentito
  dire. Il giocatore i suoi PG, il Master anche i PNG. `POST /api/luoghi/{id}/visto` (Master) `{chi: [{tipo, id}], parti: {"": 3, dove: 3,
  governo: 3, numeri: 2}}` → 204: ci sono passati; resta un ricordo, non un permesso.
- **Gli archivi** (D593): `GET /api/ricordi/archivi/{id}?tipo=&chi=` → `{organizzazione, voci: [{id, nome, campo_nome, ora, saputo, da,
  letta, testo|null, catena?}]}` come li scorre chi ne fa parte; senza `chi`, tutto (Master). `POST …/leggi` `{chi: {tipo, id}, voci:
  [id]}` → lo stesso, con quelle voci lette. 404 a chi non ne fa parte.
- `POST /api/legami/png` (Master) `{nome, ruolo?, luogo?, nota?}` → 201 nodo: PNG creato sul momento, finisce nell'archivio.
- `POST /api/legami/persone` `{char_id, nome ≤60, nota ≤300}` → 201 nodo (60 per PG, nomi unici per mappa).
  `PATCH /api/legami/persone/{id}` `{nome, nota, version}`; solo Master `{npc_id}` o `{scollega: true}`.
  `POST /api/legami/persone/{id}/png` (Master) → 201: crea un PNG con nome e nota della persona e ce la collega (409 se già collegata).
  `DELETE /api/legami/persone/{id}` toglie anche i suoi legami. Eliminare un PG toglie la sua mappa, le frecce che lo toccano
  e il suo id da `visibile_a` e `rivelato_a`.
- Diario: allegato `{kind: "png", ref: "png:3" | "per:5"}`: una persona della mappa del PG della pagina (il Master: tutte).
  `GET /api/journal/attachables` ha la lista `png`. «Annota nel diario» apre `/diario?char=&png=&nome=`.

### Segreti dei legami (`/api/legami/segreti`, solo Master)

Rotte a parte e piccole, pensate anche per strumenti o agenti del Master. Un segreto per legame: il tipo vero (`tipo`, null =
lo stesso del legame) e una `nota`; lo vedono il Master e i PG in `rivelato_a`. Ogni risposta riporta il legame
(`legame: {id, da, a, da_nome, a_nome, tipo, nota, autore}`) e `rivelato_a: [{id, nome}]`.
- `GET /api/legami/segreti[?legame_id][&char_id]` → elenco (`char_id` = quelli che quel PG ha scoperto). `GET /{id}` → uno.
- `POST /api/legami/segreti` `{legame_id, tipo?, nota ≤300, rivelato_a?}` → 201. 404 legame inesistente, 409 se ne ha già uno,
  422 se non dice niente di diverso (stesso tipo e nota vuota).
- `PATCH /{id}` `{tipo?, stesso_tipo?, nota?, rivelato_a?, version?}` (409 se cambiato). `DELETE /{id}` → 204.
- `POST /{id}/rivela` `{char_ids}` aggiunge chi lo conosce; `POST /{id}/nascondi` `{char_ids}` li toglie.

### Gestione della mappa (`/api/legami/impostazioni`, solo Master)

La finestra «Mappa dei legami» nell'area Master (Sessioni e regole). Ogni rotta risponde con lo stato intero:
`{tipi: [{key, label, tono, nascosto, base, usati, segreti}], riepilogo: {legami, legami_giocatori,
legami_giocatori_privati, persone_da_collegare, segreti, segreti_rivelati}}`.

- `GET /api/legami/impostazioni` → stato.
- `POST /api/legami/impostazioni/tipi` `{label ≤30, tono}` → 201: tipo nuovo (chiave `x_<nome>`). 409 nome già usato, 422 oltre 40 tipi.
- `PATCH /api/legami/impostazioni/tipi/{key}` `{label?, tono?, nascosto?, sposta?: -1|1}`: rinomina, colore, nascosto (non si sceglie
  per i legami nuovi, gli esistenti restano; almeno uno resta disponibile), ordine.
- `DELETE /api/legami/impostazioni/tipi/{key}[?sposta_in=altro]`: solo i tipi aggiunti dal Master (i tipi di base si nascondono).
  In uso → 409 senza `sposta_in`; con `sposta_in` legami e segreti passano all'altro tipo, e un legame che diventa doppione si
  unisce all'altro (nota e segreto compresi).

I tipi in `GET /api/legami` (`tipi`) seguono queste impostazioni e portano `nascosto`; legami e segreti accettano solo tipi esistenti
e non nascosti (422), salvo quello che hanno già.

## Richieste al Master (`/api/tickets`)

Tipi `funzione` | `contenuto` | `regola`; stati `aperta` → `in_esame` → `risolta` | `respinta` (o `ritirata` dall'autore).
Il giocatore vede solo le sue; il Master tutte. Chiusa da più di `STATISFY_TICKET_ARCHIVE_DAYS` giorni (default 7) → archivio, solo lettura (409 su ogni modifica).
- `GET /api/tickets/summary` → `{count}`: Master = richieste aperte; giocatore = sue con risposte non lette.
- `GET /api/tickets?scope=attive|archivio&status&kind&q&limit&offset` → `{total, counts, archive_days, items: Ticket[]}` (archivia prima le scadute).
- `POST /api/tickets` `{kind, title 3–120, body ≤5000, char_id?}` → 201. 429 oltre 20 richieste in attesa per utente.
- `GET /api/tickets/{id}`: aprirla come autore la segna come letta.
- `POST /api/tickets/{id}/messages` `{text ≤2000}` (autore o Master; max 100 messaggi).
- `PATCH /api/tickets/{id}` `{version?, status?, answer?, title?, body?, promote_issue?}`.
  Il Master cambia stato e risposta (per chiudere serve la risposta); l'autore solo `ritirata` o, finché `aperta`, titolo e testo (403/409 altrimenti).
  `promote_issue` su una `regola` risolta crea (una volta) una questione delle regole decisa → `issue_id`.
- `POST /api/tickets/{id}/archive` (Master, solo chiuse) e `POST /api/tickets/rotate` (Master) → `{archived, archive_days}`.

### Richieste di decisione (`kind: "decisione"`, D13)
Il canale unico per ciò che attende una decisione (combinazioni di status, specializzazioni, varianti, evoluzioni, miracoli
proposti, voci del catalogo). Le crea il codice del gioco con `app/decisioni.proponi`. Tipi attivi: `combinazione_status`
(vedi «Status e combinazioni»), dal passo 7d `evoluzione`, `variante`, `specializzazione`, `miracolo` (vedi sotto),
dal passo 11 `voce_catalogo` (vedi «Classi e razze») e, da D254, `missione` (vedi «Missioni»).
- Campi in più di `Ticket`: `decisione_tipo`, `autore_tipo` (`giocatore`, `master`, `sistema`, `modello`), `contenuto`
  (validato per tipo, con soli id), `contenuto_versione`, `esito` `{esito, contenuto, risultato, motivazione}`,
  `deciso_da`, `deciso_da_name`, `deciso_at`.
- `POST /api/tickets/{id}/decisione` (Master) `{version?, esito: "accettata" | "accettata_modificata" | "rifiutata",
  contenuto?, motivazione?}` → `Ticket`. Unica via per applicarne l'effetto. Con `accettata_modificata` serve il
  contenuto finale (validato); con gli altri esiti non si manda. 409 se già chiusa, 422 se il contenuto non è valido.
- `PATCH` non la chiude (`risolta`/`respinta` → 422); la ritira solo l'autore e solo se è una proposta di un giocatore.

### Richieste sulle abilità (`/api/richieste-abilita`, passo 7d; D2, D13, D16, D32)

Si propone qui; l'esito passa da `POST /api/tickets/{id}/decisione`. Ogni `POST` → 201 `Ticket` (`kind: "decisione"`),
con `motivazione?` (≤2000) oltre al contenuto. 404 se il personaggio non è di chi chiede, 422 con il motivo se la
richiesta non si può proporre, 429 oltre i tetti delle richieste (solo giocatori). Dentro `mech` si mandano i nomi di
tipi di danno e status come li scrive l'editor: il contenuto salvato porta i riferimenti.

| Rotta | Contenuto | Chi | Accettandola (`esito.risultato`) |
|---|---|---|---|
| `POST /evoluzione` | `{istanza_id, abilita_id}` (un ramo del catalogo che deriva da quella skill) oppure `{istanza_id, nuova: {nome, descrizione?, categoria_id?, mech?, x_ciclo?}}` | proprietario del PG, Master | nasce il ramo: `{pg_id \| npc_id, istanza_id, parent_id, abilita_id, definizione_creata}` |
| `POST /variante` | `{istanza_id, mech, contesto_dio?}` | incantesimo: proprietario o Master; miracolo: solo Master; skill: nessuno | `{istanza_id, particolarita_id}` |
| `POST /specializzazione` | `{istanza_id, abilita_id?, nuova?, contesto_dio?, proposta?}` (D112): `abilita_id` = un'abilità passiva o attiva del catalogo; `nuova` = quella da creare, con il corpo di `POST /api/abilita`. Tutti e due vuoti = da definire. **D448**: `proposta` = la specializzazione descritta a parole dal giocatore | Master; il proprietario del PG solo con `proposta` (con `abilita_id` o `nuova` → 422): se c'è già una richiesta aperta (quella nata da sola al grado X, autore `sistema`, `recipient_id` = proprietario) la proposta va lì e la rotta risponde con quella | `{istanza_id, particolarita_id, ciclo, abilita_id, definizione_creata}`; il ciclo si chiude e il personaggio riceve l'abilità |
| `POST /miracolo` | `{nome, descrizione?, dio_id, potenza_a?, potenza_b?, mech?, x_ciclo?, pg_id?, forgia?}` | proprietario del PG (`pg_id` obbligatorio), Master | `{abilita_id, pg_id?, istanza_id?, voce_forgia_id?}` |

- Evoluzione: solo skill; solo alla chiusura di un ciclo, **un ramo per ciclo** (cicli chiusi + 1 se è al grado X − rami
  già aperti > 0); una sola proposta in attesa per skill.
- Specializzazione (D112): serve il grado X. Senza `abilita_id` e senza `nuova` è «da definire»: `accettata` → 422,
  serve `accettata_modificata` con `{istanza_id, abilita_id}` oppure `{istanza_id, nuova}`. Una richiesta scritta prima
  di D112 (con `mech` e `modificatori`) si legge come «da definire». `mech` di una variante: solo `effetti`,
  `interazioni`, `rider`, `etichette`.
- Miracolo: `forgia` = `{natura, livello, costo, ricarica, voti[], contro, contro_nota}`, ciò che il wizard raccoglie
  oltre alla definizione; accettando finisce nella libreria della Forgia. Se la meccanica usa la base `potenza`,
  `potenza_a` e `potenza_b` sono obbligatori. Nessun requisito di classe, Fede o favore.
- `GET /opzioni/{istanza_id}` → `{istanza_id, nome, tipo, evoluzione: {puo, motivo, in_attesa, rami: [{id, nome,
  descrizione}]}, variante: {puo, motivo}, specializzazione: {puo, motivo, in_attesa, proposta}}`: che cosa chi chiede può
  proporre per quell'abilità (D448: anche il giocatore può proporre la specializzazione; `proposta` è ciò che ha già
  scritto). Il contesto di una specializzazione ha la riga «La proposta del giocatore»; quello di una richiesta del
  grimorio (D447) le righe «Grimorio» e «Le parole del giocatore», più `grimorio: true` e `sfere` fra cui scegliere.
- `GET /{ticket_id}/contesto` (chi può leggere la richiesta) → `{tipo, righe: [[etichetta, valore]], avviso, mech_nomi,
  mech_testo, mech_nelle_righe (il testo della meccanica è già una delle `righe`: chi mostra non lo ripete), base_testo?, miracolo?, rami?, categorie?, categoria_madre_id?, dei?, personaggi?}`: ciò che serve per
  decidere, con i nomi accanto agli id. `avviso` = perché oggi non si potrebbe eseguire ("" se si può). Di una
  richiesta accettata con modifiche spiega il contenuto finale. Per una specializzazione (D112) porta anche `abilita`
  (quella del catalogo), `nuova` (quella da creare, con `mech_nomi`, `mech_testo`, `modificatori_testi`,
  `vale_usando`), `abilita_proposta: {id, nome, tipo, testo}` (`id` vuoto se è da creare) e `nodo_abilita_id`
  (l'abilità del ciclo che si chiude); le `righe` dicono «Concede», «Effetti», «Modifica», «Vale».
- `PATCH /api/abilita/istanze/{iid}` e `POST /api/abilita/portatori/…` rispondono con `richiesta_id` quando l'abilità
  arriva al grado X e nasce la richiesta di specializzazione. **D139**: la richiesta nasce per qualunque via un'istanza
  del personaggio arrivi a X (anche un insight o una salita dati da una concessione, o il progresso oltre X); la
  rotta dice `richiesta_id` solo se è nata in quella chiamata. Un livello concesso a X non la apre (D89).
- Le vecchie rotte `POST /api/characters/{id}/evoluzione` e `POST /api/tickets/{id}/evoluzione` non esistono più (D59).

### Richieste di incantesimo e di miracolo (`/api/tickets/incanti`)

Il giocatore compone un incantesimo o un miracolo con il wizard della Forgia e lo manda al Master **come richiesta di
decisione** (D6, D13, D16): un incantesimo di tipo `incantesimo`, un miracolo di tipo `miracolo`. Si decidono da
`POST /api/tickets/{id}/decisione`, come ogni richiesta (accettata, accettata modificata, rifiutata). Le richieste di
kind `incanto` scritte prima restano da leggere (la revisione 0053 ha chiuso come `ritirata` quelle attive); la rotta
`/approva` e la correzione della bozza (`PUT`) non esistono più.
- `GET /incanti/meta` → come `GET /forge/meta`, ma solo `spells`/`miracles` e solo i PG di chi chiede.
- `POST /incanti/preview` `{kind, draft}` → come `/forge/preview` sui soli PG di chi chiede; `assign` e `force` ignorati.
- `POST /incanti` `{kind, draft, note?}` → 201 `Ticket` di decisione. La bozza deve passare tutti i passi (422 «Passo N …»);
  `draft.charId` = un PG di chi chiede (404 altrimenti). Stessi tetti delle richieste (429). Un incantesimo: contenuto
  `{nome, descrizione, sfere: [{sfera_id, ruolo, traverso}], livello_lancio, efficacia, mech, x_ciclo, pg_id, forgia:
  {origine, combo, livello, metamagia, ambiente, costo, turni, ricarica, backlash}, uso_id?}`; 422 se il PG conosce già
  quell'incantesimo, e per l'origine «improvvisato» (D401: si usa con «Improvvisa», non diventa una skill). Accettato:
  nasce la definizione nel catalogo (o vale quella che c'è con quel nome e la stessa idea, D1), il PG lo impara al
  Grado I · 1% e nasce la voce della libreria; `esito.risultato = {abilita_id, definizione_creata, variante_di_id?,
  pg_id?, istanza_id?, voce_forgia_id?}`. **Stesso nome, sfere o meccanica diverse (D405)**: nasce una variante
  collegata «Nome (PG)» (`abilita.variante_di_id`), l'originale non cambia. Il contesto si legge da
  `GET /api/richieste-abilita/{id}/contesto`, con `confronto: {esito: "variante"|"stessa", originale: {id, nome, sfere,
  livello_lancio, mech_testo}, proposta: {…}}` quando il catalogo ha già quel nome. Un miracolo non ha requisiti (D16).

## Account e amministrazione

- `User` = `{id, username, display_name, role, must_change_password}`. Con `must_change_password` (password provvisoria
  data dal Master) ogni rotta risponde 403 tranne `GET/PATCH /api/auth/me`, `POST /api/auth/password` e le uscite.
- Account disattivato: login 403 «Account disattivato» (solo con la password giusta), token esistenti 401.
- `POST /api/auth/password` `{current_password, new_password}` → `{token, user}`: chiude le altre sessioni e dà un token
  nuovo a questa. Password 8–72 byte, diversa dal nome utente e dall'attuale; tentativi sbagliati contano nel limite del login.
- `PATCH /api/auth/me` `{display_name}` → `User` (il nome utente lo cambia solo il Master).
- **La sessione che resta aperta** (D505). Un token vale 7 giorni (`config.SESSIONE_GIORNI`) da quando è emesso; porta
  `sid`, la sessione del dispositivo, che resta la stessa ai rinnovi.
  - `POST /api/auth/rinnova` → `{token, user}`: un token valido ne riceve uno nuovo della stessa sessione, 7 giorni da
    adesso (anche con la password provvisoria). Un token scaduto o revocato: 401. Il token di prima vale fino alla sua
    scadenza. Il client lo chiede al più una volta all'ora, e solo dopo un gesto dell'utente (il polling non conta);
    10 minuti prima della scadenza mostra «Resta dentro».
  - `POST /api/auth/logout` revoca il token e la sua sessione (anche i token rinnovati della stessa sessione).
- **Rientrare con un link di rientro** (D505, revisione 0119; rotte pubbliche, senza token). Il link è
  `/rientro/{segreto}`; lo genera il Master per un account esistente.
  - `GET /api/auth/rientro/{segreto}` → `{username, display_name, scade_at}`: il link è ancora aperto.
  - `POST /api/auth/rientro/{segreto}` `{password}` → `{token, user}`: la password nuova (regole di
    `POST /api/auth/password`; 422 con il messaggio, un 422 non consuma il link) vale subito, le altre sessioni
    dell'account si chiudono, il link si chiude e chi l'ha aperto entra.
  - Link sconosciuto, già usato, ritirato, scaduto o per un account disattivato: sempre 404 «Link di rientro non valido
    o scaduto.». I tentativi a vuoto contano nel limite del login per IP (poi 429).
- **Entrare con un link d'invito** (D487, revisione 0111; rotte pubbliche, senza token). Il link è `/invito/{segreto}`.
  - `GET /api/auth/invito/{segreto}` → `{nome_suggerito, scade_at}`: l'invito è ancora aperto.
  - `POST /api/auth/invito/{segreto}` `{username, password, display_name?}` → 201 `{token, user}`: l'account nasce
    giocatore, senza obbligo di cambiare la password, ed entra subito; l'invito si chiude. Nome utente e password con
    le regole di `POST /admin/users` e `POST /api/auth/password` (422 con il messaggio; un 422 non consuma l'invito).
    `display_name` vuoto = il nome suggerito, poi il nome utente.
  - Invito sconosciuto, già usato, ritirato o scaduto: sempre 404 «Invito non valido o scaduto.». I tentativi a vuoto
    contano nel limite del login per IP (poi 429 con `Retry-After`, anche per un link giusto).

Solo Master (`/api/admin`, 403 altrimenti):
- `GET /admin/users` → `AdminUser[]` = `User` + `{active, created_at, last_login_at, is_self, characters: [{id, name, classe, level}],
  invito, rientro}`; `invito` = `{id, creato_at}` dell'invito da cui l'account è nato, `null` se l'ha creato il Master;
  `rientro` = `{id, creato_at, scade_at}` del link di rientro ancora aperto (D505), `null` se non c'è.
- `POST /admin/users` `{username, display_name?, role, password?}` → 201 `{user, temporary_password?}`. Nome utente 3–30 tra
  lettere, cifre, `. _ -`, unico senza distinguere maiuscole. Senza `password` il server ne genera una provvisoria, restituita
  una sola volta; in ogni caso al primo accesso va cambiata.
- `PATCH /admin/users/{id}` `{username?, display_name?, role?, active?}`. Cambio di ruolo e disattivazione chiudono le sessioni
  dell'account. 409 se si toglierebbe l'ultimo Master attivo o se il Master cambia ruolo o disattiva se stesso.
- `POST /admin/users/{id}/reset-password` → `{user, temporary_password}` (non su se stessi); `POST /admin/users/{id}/logout-all` → 204.
- `POST /admin/users/{id}/rientro` → 201 `{user, rientro, segreto, percorso}` (D505): un link di rientro che vale 24 ore
  (`config.RIENTRO_ORE`) e una volta sola; il segreto e il percorso (`/rientro/{segreto}`) si danno solo qui, il server
  conserva l'impronta (SHA-256). Un link nuovo ritira quello ancora aperto dello stesso account. Creare il link non
  chiude le sessioni (le chiude usarlo). 409 su se stessi o su un account disattivato, 404 se l'account non esiste.
- `DELETE /admin/users/{id}` → 204 solo per account senza personaggi, tiri, pagine di diario e richieste (409 altrimenti:
  si disattiva). Un nuovo account che riceve lo stesso id non eredita i token del vecchio.
- `PATCH /admin/characters/{id}/owner` `{owner_id}` → `{id, name, owner_id, owner_name}`: il PG passa a un altro account attivo
  (409 se disattivato); il vecchio giocatore non lo vede più.
- `POST /admin/inviti` `{giorni?: 1..30 (7), nome_suggerito?}` → 201 `{invito, segreto, percorso}`: il segreto e il
  percorso del link (`/invito/{segreto}`) si danno solo qui, una volta; il server conserva solo l'impronta (SHA-256).
- `GET /admin/inviti?tutti=` → `Invito[]`, i più recenti prima: gli aperti (con `tutti=true` anche usati, ritirati,
  scaduti). `Invito = {id, stato: "aperto"|"usato"|"ritirato"|"scaduto", nome_suggerito, creato_da, creato_at, scade_at,
  usato_at, ritirato_at, account}`, con `creato_da` e `account` (l'account nato dall'invito) `{id, username,
  display_name}` o `null`; le date vuote sono `""`. Mai il segreto.
- `POST /admin/inviti/{id}/ritira` → `Invito`: il link smette di valere (anche uno scaduto si ritira). 404 se non
  esiste, 409 se è già usato o ritirato.
- `GET /admin/log?limit=1..200` → `[{id, at, actor, action, target, detail}]`: registro delle operazioni (ultime 1.000,
  mai password né segreti). Gli inviti: `invita` e `ritira` (target `invito #id`, chi è il Master), `iscrive` (chi
  agisce è l'account nato, con l'invito e il Master che l'ha creato nel dettaglio). I link di rientro (D505): `rientro` (chi è
  il Master, target il nome utente) e `rientra` (chi agisce è l'account che ha usato il link).

## Meccanica delle abilità e scontri (`/api/scontri`)

- D107: titoli, talenti e abilità scritti sulla scheda non esistono più. Un titolo o un talento del catalogo agisce con
  le abilità che concede.
- **`mech`**: la meccanica strutturata di un'abilità del catalogo (schema in `backend/app/mech.py`, versione `v: 1`).
  Ogni effetto ha Trigger, Bersaglio, Azione, Formula, Condizioni/Scaling; l'abilità ha costi, cooldown, timing,
  durata, etichette, interazioni, rider, fusione. Si scrive con le rotte del catalogo delle abilità, che la validano
  (422 con messaggio leggibile) e la salvano normalizzata. Un elemento delle liste rimaste sulla scheda (un oggetto,
  la skill di un famiglio) può ancora portare `mech`: il `PATCH` la valida nella forma e la salva normalizzata.
  Il costo (`costi[].risorsa`) è il codice di una risorsa del catalogo (`MP`, `KI`…) oppure `stack` o `cariche`; l'azione
  `risorsa` indica la sua con il codice minuscolo. Una risorsa che non esiste nel catalogo → 422. La Fede non è un costo.
- Formula, base `potenza` (solo miracoli; D16, D27): l'effetto vale `pct% × (a + b × Fede)`, `pct` = 100 se manca. `a`
  e `b` arrivano con l'abilità (`potenza: {a, b, fede}`), la Fede è quella di chi invoca. Nessun moltiplicatore, nessun
  requisito. Gli status addosso a chi invoca con il modificatore `potenza_miracoli` la aumentano del loro valore in
  percentuale (negativo = la diminuiscono). `templates[].miracolo` = `{mech, potenza_a, potenza_b}`: il modello
  convertito per un miracolo (null se non ha valori da convertire).
  `GET /forge/meta` → `mech.resources` elenca i codici ammessi (quelli del catalogo più stack e cariche).
- **Forgia:** passo «Meccanica» per `spells` (2° passo, obbligatorio), `miracles` (3°, obbligatorio) e `skills`
  (penultimo, facoltativo); `computed.mech = {text, errors}`, con costo e ricarica del wizard già inclusi. Gli incantesimi
  non hanno più `category` né la stima `computed.effect`: che cosa fanno lo dice la meccanica; `GET /forge/meta` → `mech` (vocabolario, catalogo status, 74 modelli). `mech.damage_types` = i nomi dei tipi di danno fra cui scegliere, composti dal catalogo (D41): i tre di sistema, le sfere, i domini divini, gli status che infliggono un danno proprio. Una meccanica indica il tipo con il nome; un nome che non è nell'elenco viene rifiutato al salvataggio («Tipo di danno sconosciuto»).
  `mech.status` = `{status: {nome: {polarita, stack_max?, soglia?, diventa?, mod, tipo?, negativo?, desc}}, modifiers: {chiave: testo}}`
  viene dal catalogo degli status (non archiviati, nell'ordine del catalogo): la forma è quella di sempre, con `mod` sempre presente.
- **Status nelle meccaniche:** `azione.status`, `condizioni[].status`, `scaling[].status`, `costi[].status` e
  `interazioni[].consuma_status` indicano uno status con il suo nome. Il nome diventa un id in un punto solo
  (`app/status.py`, `risolvi`), confrontato come ogni voce del catalogo (senza maiuscole, accenti, spazi doppi) o per alias:
  «veleno» è il Veleno del catalogo. Un nome che non è nel catalogo, in un'abilità già scritta su una scheda, non è un
  errore: resta un'etichetta senza meccanica (`status_id: null`) e non crea mai una voce (D4). Gli editor invece lo
  rifiutano: catalogo delle abilità, Forgia e richieste di incantesimo accettano solo status del catalogo.
- **Scontro** (uno attivo alla volta; stato del motore `backend/app/engine.py`):
  - `GET /api/scontri/attivo` → `{scontro: {id, name, version, state, mine, master, can_undo} | null}` (abilità dei
    nemici nascoste ai giocatori).
    **Status nascosti (D53):** solo il Master riceve gli status con `nascosto: true` e le righe di `state.registro` (e di
    `result.eventi`) che li nominano. Chi non è il Master non riceve né gli uni né le altre; dove serve legge la stessa
    notizia senza il nome («Kelvin subisce 5 danni. HP 2.405.», «Eric salta il turno.»).
  - `GET /api/scontri/candidati` (Master): incontri aperti e PG con il numero di abilità con meccanica e, per ogni PG,
    `status: [{id, nome, polarita, durata_s, turni, stack, visibile}]`: ciò che ha già addosso e porterà nello scontro
    (D52; solo un'informazione).
  - `POST /{id}/chiudi` (Master): gli status restano addosso (D4, D49), tranne quelli con il flag `termina_con_scontro`
    (Legame, Provocato e i loro derivati: D51), che si tolgono; il registro lo dice.
  - **Le abilità degli esemplari (D400).** Un esemplare entra con le abilità della sua specie e le sue (istanze
    sull'esemplare), con ricariche e storico d'uso suoi; le statistiche restano quelle della scala del livello.
  - **Una cura rialza (D399).** Una cura su un alleato inerme, non morto, lo rialza («si rialza»); su un alleato morto
    (la morte del Master, un esemplare non più vivo) → 422 «è inerme: non può essere scelto come bersaglio».
  - **Sopra il nucleo (D224, D226–D228).** Ogni portatore che entra (PG, PNG, esemplare) lo carica il nucleo; prima di
    ogni azione lo scontro rilegge dalle tabelle risorse, status, ricariche a turni e lunghe (con gli usi fatti), scudo
    speso e posizione della plancia (D226: una sola ricarica; una ricarica a turni partita in scontro è subito sulla
    scheda e scala di 6 secondi alla fine di ogni turno di chi l'ha usata); dopo, riscrive solo ciò che cambia. La
    posizione cambiata da un'abilità torna sulla plancia (D227). Chi entra in uno scontro nuovo porta le ricariche a
    turni che ha, anche quelle prese fuori dagli scontri (D230, che supera la scelta 3660); «Nuovo scontro» sulla
    plancia e la morte le azzerano. «Annulla» rimette anche ricariche lunghe, scudo speso, copie e cariche degli oggetti (D228).
  - `POST /api/scontri` (Master) `{encounter_id?, pg_ids?, png?: [{id, lato: "alleati"|"nemici"}], creature?: [{creatura_id?, name?, count, level?, rarity?, size}], tiri?}`.
    `png` (D224): i PNG entrano come ogni entità, con id `g<id>` (anche in `/{id}/aggiungi`); `candidati` ha `npcs: [{id, name, level}]`.
    **D68**: `creatura_id` = la specie del Bestiario (non trovata → 404); senza, la specie è quella che ha quel `name`
    (o alias), e un nome nuovo la crea come abbozzo. Serve almeno uno fra `creatura_id` e `name` (422); con la specie,
    `name` è il nome dell'esemplare. `level` e `rarity` omessi = livello di base e rarità della specie; se la specie
    non li ha, livello 1 e Comune come prima. Indicati, valgono per quegli esemplari e la specie non cambia.
    `rarity` = la chiave della scala (`raro`); il nome («Raro») si riconosce ancora. Lo stesso vale per `creature` di
    `POST /api/scontri/{id}/aggiungi`. `GET /api/scontri/candidati` ha in più `bestiario: [{id, nome, alias,
    livello_base, rarita, rarita_nome}]` (le specie non archiviate) e `rarita: [{chiave, nome, grado}]`.
    **D236**: con `encounter_id` entrano gli esemplari dell'incontro (vivi, con le ferite che hanno), non esemplari
    nuovi; se l'incontro non era avviato, lo scontro lo avvia (nascono gli esemplari come con «Avvia»). In
    `/{id}/aggiungi` con `encounter_id` entrano solo quelli che non sono già nello scontro (nessuno → 422 «Niente da
    aggiungere»). «Annulla» dopo averli aggiunti li fa uscire dallo scontro senza cancellarli.
  - **D437**: `anteprima`, `azione`, `reazione` (e il gesto fuori scontro) accettano `grado_lancio?` (intero ≥ 1): il
    grado a cui lanciare un incantesimo, fino al proprio; serve il flag `frazionamento` (422 «…frazionarlo…» senza).
    Il combattente ha `frazionamento` e `reazione_improvvisata` (D439: con il flag `reazione` accetta `improvvisato`).
  - **D433**: un incantesimo con `tempo_lancio` > 1 turni in scontro non si risolve subito: `state.in_attesa` ha
    `{tipo: "canalizzazione", lancio: true, turni, tempo_lancio, …}`; l'effetto arriva alla fine del turno in cui
    `turni` arriva a 0. `POST /{id}/combattenti/{cid}` `{interrompi: true}` (Master) lo interrompe (409 se non c'è).
  - `POST /{id}/anteprima` `{attore, abilita, nodi?, bersagli}` → `{passi, richieste, stima, reazioni, paradigma, avviso?}`
    (nessuna modifica). D422: un'abilità che oggi non si può pagare o è in ricarica si calcola come se si potesse, con
    `avviso` = il perché.
  - `POST /{id}/azione` `{version, attore, abilita, nodi?, bersagli, tiri?, forza?}`: i tiri mancanti li fa il server;
    se un nemico può reagire la risposta ha `result.esito = "reazione"` e una finestra in `state.in_attesa`.
  - **Improvvisare (D401)**: `anteprima` e `azione` accettano `improvvisato: Definizione` al posto di `abilita`
    (esattamente uno dei due, altrimenti 422). `Definizione = {nome, descrizione?, sfere: [id], livello_lancio (1–10),
    mech, fonti?: [id], visti?: [id]}`. L'azione la applica solo il Master (403 per il giocatore, che ne vede
    l'anteprima). L'abilità entra nello stato con la chiave `imp:<n>`, non si mostra e non si riusa (422); l'uso si
    registra senza istanza, con la definizione. Dopo ogni incantesimo i PG combattenti che vedono chi lancia ricevono
    un visto (D403).
  - `POST /{id}/reazione` `{version, finestra, attore?, abilita?, bersagli?}` (senza attore = nessuna reazione).
  - **D503**: `GET /api/scontri/attivo` rilegge risorse e status dei portatori dalle tabelle (come `pull` prima di
    un'azione) senza scrivere e senza avanzare `version`. Ogni status dello stato porta `durata` («60 min», «3
    turni», assente per «finché l'origine lo mantiene») ed `effetti` (i modificatori del catalogo: «DEX −5»), anche
    sulle righe di `GET /api/status/portatori/…` e nello `status` della scheda; ogni combattente porta
    `iniziativa_dado` (il d20 del tiro; `iniziativa` è il totale). `POST /fine-turno` scrive nel registro
    «‹nome› passa e chiude il turno.».
  - `POST /{id}/mantenuto/stop`, `POST /{id}/fine-turno`, `POST /{id}/combattenti/{cid}` (Master: hp/mp/sp,
    rimuovi_istanza, remove_status, vivo (solo `true`, «Rialza»: D559); hp, mp e sp si fermano al massimo e il registro lo dice; MP a chi ha massimo
    0 → 422 «non ha MP»; **D425**: `hp` ≤ 0 senza `vivo` fa cadere il combattente come un colpo), `POST /{id}/annulla` (Master, ultimi 10 stati), `POST /{id}/chiudi` (Master).
    `rimuovi_istanza` = l'id (`istanza`) dello status da togliere, 404 se quel combattente non lo ha; `remove_status`
    (il testo mostrato) resta per ciò che non è salvato: etichette senza meccanica e status delle evocazioni.
  - D408 (revisione 0100), solo il Master: `GET /{id}/ricompense?modo=intera|divisa` → `{scontro_id, nome, attivo,
    gia_assegnate, exp_gia_data, modo, nemici: [{cid, nome, livello, rarita, sconfitto, uscito, creatura_id, contato,
    inerme}], exp: [{pg_id, nome, livello, exp_pct, piena, pct, livello_dopo, exp_dopo, saliti}], bottino:
    [{istanza_id, oggetto_id, nome, quantita, da: {cid, nome, creatura_id}}], destinatari: [{id, nome}]}`.
    `POST /{id}/ricompense` `{modo?, exp? (vero), nemici?: [{cid, inerme?}], pg_ids?, bottino?: [{a (pg_id),
    istanza_id | oggetto_id, quantita?}]}` → `{exp, bottino: [{pg_id, nome, oggetto_id, oggetto, quantita, da}],
    messaggi}`. A scontro chiuso (422 prima), una volta (409). Senza `nemici` contano i caduti; un inerme dà metà
    (regole `exp_*`); **D430**: un fuggito (`nemici: [{cid, fuggito?}]`, di base chi è uscito) dà la parte
    `exp_fuggiti_fattore`. L'EXP va ai PG che hanno combattuto (o a `pg_ids`); se lo scontro nasce da un incontro della
    Forgia già chiuso non si dà, se è aperto si chiude. Il bottino: un oggetto nella borsa di un esemplare caduto
    (`istanza_id`) o del catalogo (`oggetto_id`), a un PG al tavolo o che ha combattuto (D434; 422 altrimenti). Ogni dono è
    una riga di `ricompensa`; anche la chiusura di un incontro della Forgia scrive le sue.
  - D409: lo scontro ricorda `sessione`, `ora_inizio`, `ora_fine`; `GET /candidati` dà `presente` per ogni PG (D406).
  - Il giocatore agisce solo con i propri PG (e le loro evocazioni), nel proprio turno o in una finestra di
    reazione; `forza` solo il Master. `version` diversa → 409. Le risorse dei PG si sincronizzano con la scheda.
  - Combattente: `hp/hp_max`, `mp/mp_max`, `sp/sp_max` e `risorse: {"<id>": {id, codice, nome, colore, aspetto, campo, att?, max?, regen}}`,
    le risorse che possiede per id del catalogo (`aspetto` = barra o tacche; i valori sono esatti, con i decimali). Per HP, MP e SP (`campo` = "hp"/"mp"/"sp") il valore sta nei campi del
    combattente; per le altre (es. KI) in `att` e `max`. `regen` = `{ogni, quanto}` a fine turno, o `null`. Creature ed
    evocazioni non hanno `risorse`. A fine turno ogni combattente che possiede una risorsa con `regen` la recupera (D29).
    `state.codici_risorse` = `{CODICE: id}`, con cui il motore trova la risorsa indicata da un costo.
  - **D117**: un PG porta in `stat` anche `bonusFortuna`; si somma al tiro per colpire dopo i limiti 5–95 (passo
    «Colpire X: Bonus Fortuna +…») e al critico sotto il tetto del 75%. Chi non lo porta ha 0.
  - Status addosso a un combattente: `{nome, polarita, stack, turni, durata_s, valore, stat, fonte, mod, dispellabile,
    negativo, status_id, istanza?, origine?, aggiunte?, eccezione?}`. `aggiunte` (D120) = `[{status_id, valore, nome, mod,
    negativo, stat}]`, ciò che l'istanza porta in più (uno scudo aggiunto si consuma lì); `eccezione` (D122) = la priorità «si unisce comunque» data all'istanza. A fine turno uno
    status scaduto con «alla scadenza applica» applica il suo (D113 §6, D131: l'applicazione completa, con l'origine dello
    status scaduto; la probabilità è un tiro `d100` con la chiave `scadenza:<combattente>:<scaduto>:<status>`).
    `status_id` = id della definizione nel catalogo (`null` = etichetta senza meccanica); `nome` è solo ciò che si mostra
    («Veleno», «Modifica: precisione»); `mod` = i comportamenti della definizione, ereditati compresi (D113: sempre
    `{flag: true}`). Da D122 l'operazione `trasforma` delle meccaniche non c'è più (422): una trasformazione è
    `status_applica` di uno status derivato da «Forma». Il catalogo usato dal motore
    non è nella risposta. `durata_s` = secondi rimanenti (`null` = finché non viene rimosso); `turni` = la stessa durata
    in turni (÷ 6). A fine turno di chi lo porta lo status perde 6 secondi.
  - **Passo 6b — status e creature salvati.** Gli status di PG e creature stanno sul portatore e restano addosso alla
    chiusura dello scontro: `istanza` = id della riga salvata (assente per etichette ed evocazioni); `origine` = la voce
    del catalogo che l'ha causato, se c'è (oggi: il Gelo per il Congelato nato dalla soglia). Lo stato dello scontro ne
    tiene una copia: prima di ogni azione la rilegge (uno status dato o tolto dal Master fuori dallo scontro, o scaduto
    per il tempo passato, compare alla prossima azione), dopo riporta le differenze. Chi entra in uno scontro porta con
    sé gli status che ha addosso; uno status arrivato da fuori ha `fonte: ""`.
    Ogni creatura è un esemplare salvato di una voce del bestiario: il combattente resta `n1`, `n2`… e porta
    `creatura_id` (l'id dell'esemplare). Il nome della riga (`name`) diventa la voce: trovata per nome o alias, oppure
    creata come abbozzo. I PV dell'esemplare si salvano a ogni azione. «Annulla» riporta anche le righe salvate a
    com'erano. Le evocazioni non hanno `creatura_id`: restano nello stato.

### Usare le abilità (passo 7c; D2, D10, D30, D59)
Si usa solo un'abilità del catalogo che il personaggio conosce (`pg_abilita`), indicata per id.
- **Paradigma** (`nodi: [id di istanze]`, facoltativo in ogni rotta d'uso): i nodi con cui l'abilità viene eseguita.
  Vuoto = i predefiniti. 422 se un nodo non appartiene agli alberi dell'abilità, o se più nodi dello stesso albero non
  sono tutti padroneggiati. `paradigma` su un'abilità = gli alberi fra cui scegliere:
  `[{sfera_id, sfera, radice_id, nodi: [{id, abilita_id, nome, parent_id, profondita, grado, x, padroneggiato}], predefinito: [id], complessivo}]`.
  Skill: il suo albero. Incantesimo: un albero per sfera (quello della conoscenza della sfera; `radice_id: null` e
  nessun nodo se non l'ha studiata). Miracolo: l'istanza sola.
- **Anteprima** (`paradigma` nella risposta di `anteprima`): `{alberi: [{sfera_id, sfera, nodi, nomi, grado}], grado, efficacia, livello_lancio, overcast, note}`.
- **Scontro**: `abilita` è la chiave data dallo stato, `combattenti[..].abilita[..].id` (`ist:<id>` per le abilità del
  catalogo, `Attacco` per l'attacco base). Ogni voce porta anche `istanza_id`, `abilita_id`, `paradigma`,
  `livello_lancio`; `etichette` e `costi` hanno i nomi (codice della risorsa), non i riferimenti.
  `POST /{id}/anteprima`, `/azione`, `/reazione` accettano `nodi`. `mantenuti[].abilita` e `in_attesa[].abilita`
  usano la stessa chiave; `mantenuti[].nome` e `in_attesa[].nome` sono ciò che si mostra.
  `cooldown`, `ricarica_lunga`, `usi`, `cariche`, `contatori` e `usi_ricarica` usano invece `abilita[..].uso`, la
  chiave d'uso: è dell'abilità (`voce:<id>`), la stessa per tutte le sue istanze (D86, più sotto).
  Lo stato si rilegge dal catalogo a ogni azione.
- **`GET /api/characters/{id}/abilita`** → `{abilita: [...], bersagli}`: solo le istanze con una meccanica, con
  `istanza_id`, `paradigma`, `ricarica`, `usi_per_ricarica`, `usi_fatti`, `usi_disponibili` (D86, D96).
- **`POST /api/characters/{id}/abilita`** e **`/anteprima`** `{istanza_id, nodi?, bersaglio?, tiri?}`. 404 se il PG non
  conosce quell'istanza; 422 se non ha una meccanica. La risposta dell'uso ha `uso` (la riga dello storico).
  `combat.cooldowns[]` = `{name, turns, abilita_id, secondi, lunga, usi}`: la ricarica è dell'abilità (D73, D86, più sotto).
- **Storico (solo Master)**: `GET /api/abilita/istanze/{id}/usi` → `{istanza_id, usi: [Uso], paradigma, complessivo, padroneggiata}`;
  `Uso` = `{id, istanza_id, scontro_id, turno, bersagli, insieme_a, esito, at, grado, livello_lancio, overcast, overcast_calcolato, usata_da, nodi: [{istanza_id, nome}]}`.
  `POST /api/abilita/istanze/{id}/usi` `{nodi?, esito?}` → 201: uso registrato a mano (un PNG, un'abilità giocata a voce).
  `PATCH /api/abilita/usi/{id}` `{overcast: bool}`: il Master toglie o rimette l'overcast dopo il lancio.
  Da D395 togliere l'overcast o cambiare `backlash_avvenuto` mette, toglie o sostituisce anche lo status della fascia su chi
  ha lanciato, nella stessa chiamata (`uso.backlash.fascia_applicata`). **D421**: se cambia «è avvenuto» cambia anche la
  vita di chi ha lanciato (restituita fino al massimo, o tolta; con «a terra» a 0): `uso.backlash.danno_applicato` (la
  vita tolta dal backlash) e `uso.backlash.correzione` `{vita (+ restituita, − tolta), lancio, bersagli, da_fare}`.
  **D442**: la vita dei bersagli si rifà da sola (`bersagli`: [{portatore, nome, vita}]); `da_fare` resta per ciò che
  non si rifà (gli status). **D438**: `{livello_lancio}` (solo un improvvisato) corregge il livello dopo il lancio e
  rifà scarto, overcast e backlash come sopra; **D451**: ricalcola il Mana sul grado e restituisce o toglie la
  differenza a chi ha lanciato (`uso.definizione.mana_corretto`: [{risorsa, pagato_prima, pagato_ora, cambio}]).
- **Scheda** (`Character.abilita[]`), campi nuovi: `padroneggiata`, `radice_id`, `complessivo` (solo sulle radici),
  `sfere_ids`, `dio_id`, `livello_lancio`, `efficacia`. `mech` è salvata con i riferimenti; `mech_nomi` è la stessa con i nomi, tranne gli status, che restano per id (D356).
- **Status** (`Character.status[]`): `origine_pg_abilita_id` = l'istanza che l'ha causato; `origine_abilita` = il nome
  della sua definizione, letto dal catalogo.
- **Catalogo** (`/api/abilita`): `livello_lancio` (1–10, solo incantesimi) ed `efficacia` (≥ 1) in creazione, modifica
  e lettura. Dentro `mech` salvata: `costi[].risorsa` e `azione.risorsa` = `voce:<id>` (o `stack`, `cariche`);
  `etichette[]` e `rider[].etichetta` = `voce:<id>` se sono una sfera, altrimenti testo; `trigger.abilita`
  (dopo_abilita), `interazioni[].dopo`, `fusione[]` = `voce:<id>` di un'abilità, `attacco`, oppure `#etichetta`;
  `azione.stat` = una statistica di combattimento (`precisione`, `evasione`, `critico`, `blocco`, `difesa`,
  `difesaMag`, `moltFis`, `moltMag`, `iniziativa`) oppure `voce:<id>` di una statistica del catalogo o di un tipo di
  danno; `azione.nome` di `evoca` = `voce:<id>` della specie nel bestiario (un nome nuovo la crea come abbozzo).
  In ingresso si accettano i nomi; un'abilità citata o una statistica che non è nel catalogo → 422.
  Un combattente evocato porta `specie_id`. Uno status addosso porta `statistica_id` quando si riferisce a una
  statistica del catalogo (`chiave` ne è il nome).
- **Forgia**, incantesimi: `computed.reqs[]` = `{s, rec, has, complessivo, pct, studiata, status: "ok"|"overcast"}`,
  solo informazione; `computed.avvisi[]`; niente `missing`, `overcast_auto`, `meta.combo_grade`. `assign-preview` →
  `info[]` (solo da leggere). Le richieste di incantesimo: `card.info[]`.

## Catalogo delle abilità (`/api/abilita`, solo master)
Le definizioni di base delle abilità (passo 7a; D1, D3, D16, D20, D34, D60): una sola per tutti, con id. Nulla si
cancella: si archivia. Ogni risposta, anche dopo una scrittura, è il catalogo intero:
`Catalogo = {id?, abilita: [AbilitaDef], categorie: [CategoriaSkill], tipi: [{key, nome}], sfere: [{id, codice, nome,
archiviata}], dei: [{id, nome, dominio, archiviata}], x_predefinito: 10, flag: [{v, nome}], dati_richiesti: {comportamento:
"tipo_danno"|"statistica"|null}, ogni_tipo: {rif: "*", per: ["resistenza"]}, un_solo: ["tick_danno", "riflesso"], tipi_danno: [{rif, nome, origine, archiviata}],
statistiche: [{id, nome, archiviata}], derivate: [{key, nome}], status: [{id, nome, archiviata, concede}], avviso_aggiunta,
senza_dato: [{id, nome, comportamento}], potenza_c_predefinita, anteprima_potenza: {gradi, fedi}}`; `id` = l'abilità o la
categoria appena creata o modificata. `flag` = i flag di comportamento che una passiva può portare (D83, D112: `incantatore` e i 27 comportamenti che prima stavano sugli status).
`dati_richiesti` (D121) = quale dato chiede ogni comportamento (`null` = solo l'istanza di uno status lo sa); `un_solo`
(D127, D128) = i comportamenti che infliggono danno (danno a turno, danno riflesso): il loro dato è **un tipo di danno solo**
(422 senza, con due, o con «ogni tipo»; «puro» si sceglie apposta); `senza_dato` =
le abilità con un comportamento che chiede un dato e non ce l'ha (non agisce finché il Master non lo sceglie);
`status` = fra cui scegliere effetti aggiunti ed eccezioni (D120, D122); `concede` (D132) = lo status concede qualcosa
(suo o da uno status da cui deriva). Come effetto aggiunto non lo trasmette: l'editor lo segnala con il testo
`avviso_aggiunta` («le abilità concesse da questo status non verranno trasmesse»). Non blocca nulla.
Ogni `AbilitaDef` ha `flags: string[]`. `POST` e `PATCH /api/abilita` accettano `flags` (in una modifica diventano
esattamente quelli mandati): solo per il tipo `passiva` e solo fra quelli di `flag`, altrimenti 422. Chi possiede una
passiva con un flag è ciò che il flag dice, da qualunque fonte la abbia.

`AbilitaDef = {id, nome, tipo, descrizione, stato, archiviata, x_ciclo, alias, dio_id, dio, potenza_a, potenza_b, mech,
mech_nomi, mech_testo, mech_versione, sfere: [{id, codice, grado_richiesto}], tipi_danno, sfera_id, sfera,
sfera_radice_id, deriva_da_id, deriva_da, rami, categoria_id, categoria, vale_usando_id, vale_usando, flags, dati,
senza_dato, aggiunte, eccezioni}`.
- **Solo una passiva** (altri tipi con un elenco non vuoto → 422). In `POST` e `PATCH` (in `PATCH`, assente = non si
  tocca; con `flags` o `dati` il dato si ricontrolla tutto, e un comportamento tolto perde il suo dato):
  - `dati` (D121) = `{comportamento: [elemento]}` per `resistenza`, `vulnerabilita` (`{tipo_danno: rif}`; `"*"` = ogni
    tipo, solo per la resistenza) e `stat_mod` (`{statistica_id}` o `{derivata: chiave}`); almeno un elemento, al più 30.
    In lettura ogni elemento ha anche `nome`; `senza_dato` = i comportamenti dell'abilità ancora senza dato. 422: un
    comportamento che chiede un dato e non lo ha, un dato per un comportamento che non lo chiede, `provocazione` o
    `legame` su una passiva (lo sa solo l'istanza di uno status: «descrivilo con uno status»).
  - `aggiunte` (D120) = `[{status_id, aggiunge_status_id, valore?}]` (al più 20): quando chi la possiede applica
    `status_id` (o un suo derivato) agendo, con la condizione d'uso della passiva, l'istanza porta anche ciò che
    `aggiunge_status_id` fa da sé, con l'intensità `valore` (vuota = quella dell'istanza): comportamenti e righe, **mai
    ciò che concede** (D132: chi lo vuole applica lo status vero e proprio). 422: status che non c'è, i due uguali, la
    stessa coppia due volte, valore non numerico.
  - `eccezioni` (D122) = `[{status_id, priorita}]` (al più 20; priorità intera da −1000 a 1000, più bassa = precedenza più
    alta; la regola di ramo ha 1): gli status che applica si uniscono comunque. 422: status che non c'è, lo stesso due volte.
  - `modificatori`: anche `usi_ricarica` sulla passiva stessa (§13.1: scudo o salvavita consumati sono un uso).
- `vale_usando_id`, `vale_usando: {id, nome} | null` (D112): la **condizione d'uso** di una passiva. Vale usando
  quell'abilità o un suo discendente; vuoto = vale sempre. In `POST` e `PATCH`: `vale_usando_id` (in `PATCH`, `null`
  toglie la condizione; assente la lascia). 422: su un'abilità che non è passiva; verso sé stessa; verso un'abilità
  che non è nel catalogo; verso un'altra passiva.
- `tipo`: `incantesimo` | `miracolo` | `skill` | `passiva` | `attiva` (le ultime due: abilità concesse dai titoli). Non
  cambia mai. Il nome è unico dentro lo stesso tipo, alias compresi (D34).
- `x_ciclo`: il grado X; `null` = `x_predefinito`.
- `mech`: la meccanica com'è salvata. Tipi di danno e status sono riferimenti: `fisico`, `magico`, `puro` oppure
  `voce:<id>` (D41). `mech_nomi` è la stessa con i nomi, per mostrarla e per l'editor delle meccaniche, tranne gli status, che restano
  per id (`voce:<id>`, l'id nell'applicazione: D356); `mech_testo` il
  riepilogo leggibile. `null` = non ancora definita.
- `sfere`: solo incantesimi. `grado_richiesto` è sempre `null`: non stimato (D3). `tipi_danno`: i nomi dei tipi di
  danno derivati, dalle sfere di un incantesimo o dal dominio del dio di un miracolo.
- `dominio_id`, `usa_potenza` (passo 7d): il dominio del dio e se la meccanica ha un effetto con base `potenza`. Se la
  usa, `potenza_a` e `potenza_b` sono obbligatori (422). Un miracolo rifiuta le basi `incantesimo` e `arma` e i
  moltiplicatori magico e fisico. **Il tipo di danno di un miracolo (D200)** si sceglie scrivendolo, fra fisico, magico,
  puro, le sfere, il dominio del dio e i domini che ne derivano (422 per gli altri, anche cambiando il dio); un danno
  senza tipo prende il dominio del dio. Scritto, resta quello.
- D193: una formula può leggere una statistica di chi usa: `{"molt": "statistica", "stat": "FED", "coeff": 0.5}` (in
  ingresso il codice o il nome; salvata `voce:<id>`): il valore × `coeff` × la statistica. Solo statistiche del
  catalogo (422 per una di combattimento o un tipo di danno), non con le basi `incantesimo` e `arma`.
- D199: anche un'abilità passiva può usare la base `potenza`: è la potenza del miracolo in uso a cui aggiunge
  l'effetto (fuori da un miracolo vale 0).
- `dio_id`, `potenza_a`, `potenza_b`: solo miracoli. Potenza = `a + b × Fede` (D16, D27): la usano gli effetti con base
  `potenza`, ognuno con la sua percentuale. Cambiarli vale subito per chi conosce il miracolo.
- `sfera_id`: la skill è la conoscenza di quella sfera, una per sfera. `deriva_da_id`: la skill è un ramo di
  quell'altra (D20); `sfera_radice_id` è la sfera che eredita dalla radice. `rami`: quante skill ne derivano.
- `categoria_id`: solo skill (D60).

`CategoriaSkill = {id, nome, descrizione, alias, archiviata, skill}`; `skill` = quante skill del catalogo la usano.

- `GET /api/abilita` → `Catalogo`, archiviate comprese.
- `POST /api/abilita` `{tipo, nome, descrizione?, mech?, dio_id?, potenza_a?, potenza_b?, sfere?: [id], sfera_id?,
  deriva_da_id?, categoria_id?, x_ciclo?, alias?: [str], livello_lancio?, efficacia?, potenza_c?, modificatori?, flags?,
  vale_usando_id?, dati?, aggiunte?, eccezioni?, abbozzo?}` → 201 `Catalogo`. `abbozzo: true` (D6, scelta 4800): nata da un
  nome scritto al volo, compare in «Da completare».
- `PATCH /api/abilita/{id}` con gli stessi campi tranne `tipo` e `abbozzo` → `Catalogo`. Cambiano solo i campi presenti; un campo
  presente con `null` svuota il valore. Vale subito per chiunque conosca l'abilità. Un abbozzo modificato diventa definito.
- `POST /api/abilita/{id}/archivia`, `POST /api/abilita/{id}/ripristina` → `Catalogo`.
- `POST /api/abilita/categorie` `{nome, descrizione?, alias?}` → 201; `PATCH /api/abilita/categorie/{id}` (anche `primo_grado`, D535);
  `POST /api/abilita/categorie/{id}/archivia` e `/ripristina` → `Catalogo`. Una categoria archiviata non si propone
  più; le skill che la usano la conservano.
- Tutto si indica per id. Solo dentro `mech` si accettano i nomi dei tipi di danno e degli status, come li scrive
  l'editor delle meccaniche: il server li traduce in riferimenti e così li salva. Uno status che non è nel catalogo è
  rifiutato (422): si sceglie dall'elenco, oppure si crea prima in Mondo → Catalogo → Status (D4). Vale anche per i
  wizard della Forgia e per le richieste di incantesimo.
- 422 con un messaggio leggibile: nome già usato in quel tipo, miracolo senza dio, dio o potenza su un altro tipo,
  sfere su ciò che non è un incantesimo, categoria, sfera o derivazione su ciò che non è una skill, conoscenza di una
  sfera che esiste già, ramo che deriva da se stesso, meccanica non valida, tipo di danno o risorsa che non esistono.
  404 se l'abilità o la categoria non esiste. 403 per i giocatori.
- Dare un'abilità del catalogo a un personaggio: vedi «Abilità dei personaggi», qui sotto.
- Passo 7b: `deriva_da_id` non si cambia più se qualche personaggio conosce quella skill (422): sposterebbe un ramo
  del suo albero.

### Abilità dei personaggi (passo 7b; D1, D2, D20, D32; solo master)
L'istanza dice «questo personaggio conosce quella definizione»: la indica per id e non ne copia né il nome né la
meccanica. Ciò che le risposte portano è l'**abilità effettiva**, calcolata a ogni lettura dalla definizione e dalle
particolarità dell'istanza. Il portatore è un PG o un PNG (`tipo` = `pg` | `npc`). Ogni risposta è
`Conosciute = {portatore: {pg_id | npc_id, nome}, abilita: [AbilitaConosciuta], id?, avvisi?, tolte?}`.

`AbilitaConosciuta = {id, abilita_id, parent_id, profondita, nome, tipo, descrizione, archiviata, categoria_id,
categoria, sfere: [codice], dio, sfera, deriva_da_id, x, grado, pct, cicli_chiusi, usi, acquisita_at, mech, mech_nomi,
mech_testo, mech_base, varianti: [Particolarita], specializzazioni: [Particolarita], potenza?, puo_evolvere?}`.
- `potenza` (passo 7d, solo i miracoli con i due numeri definiti): `{a, b, fede, valore}`, la potenza `a + b × Fede` con
  la Fede di quel personaggio (dal flag `fede`). `puo_evolvere` (solo le skill): ha un ciclo chiuso, o lo sta
  chiudendo, senza ancora il suo ramo: si può proporre l'evoluzione.
- `id` è l'istanza; `abilita_id` la definizione. Nome, tipo, descrizione, categoria, sfere e dio si leggono dalla
  definizione: cambiano per tutti quando cambia lei.
- L'elenco è già ordinato come un albero: ogni radice (in ordine alfabetico) seguita dai suoi rami. `parent_id` è
  l'istanza della skill madre, `profondita` quanto è annidata (0 = radice).
- `x` = il grado che chiude il ciclo (quello della definizione, 10 se non indicato). `grado` da 1 a `x`, `pct` da 0 a
  100, `cicli_chiusi`, `usi` (li scriverà il passo 7c).
- `mech` = la meccanica della definizione più ciò che aggiungono le varianti, con i riferimenti; `mech_nomi` la stessa
  con i nomi (gli status per id, D356); `mech_testo` il riepilogo; `mech_base` dice se la definizione ha una meccanica. Le specializzazioni non
  entrano in `mech`: sono passive a parte.

`Particolarita = {id, tipo: "variante" | "specializzazione", mech, mech_nomi, mech_testo, mech_versione, grado_nascita,
ciclo, concessa_da, concessa_da_nome, contesto_dio, ticket_id}`. `mech` contiene solo `{v, effetti, interazioni, rider,
etichette}`: ciò che aggiunge alla base. **Una specializzazione (D112)** ha in più `abilita_id`, `abilita` (`{id,
nome, tipo, testo, descrizione, archiviata, mech_testo, vale_usando_id, vale_usando, modificatori}`),
`concessa_istanza_id` e `tiene_istanza` (falso se il personaggio aveva già quell'abilità da un'altra fonte); la sua
`mech` è sempre vuota, e `mech_testo` e `modificatori` sono quelli dell'abilità concessa.

Da D112 ogni `AbilitaConosciuta` porta anche `particolarita_id` (l'istanza esiste perché quella specializzazione la
concede; altrimenti vuoto), `vale_usando_id`, `vale_usando`; una passiva porta `modificatori` (le sue righe con i
nomi). `concessa_da` di un'abilità avuta da una specializzazione: `{concessione_id: null, fonte_id: null, fonte:
"Specializzazione di Dardo Arcano, ciclo 1", fonte_tipo: "specializzazione", vincolata: true, particolarita_id,
nodo_abilita_id, nodo_istanza_id, ciclo}`.

- `GET /api/abilita/portatori/{tipo}/{id}` → `Conosciute`. Le abilità di un PG arrivano anche con la sua scheda
  (`Character.abilita`), al Master e al proprietario.
- `POST /api/abilita/portatori/{tipo}/{id}` `{abilita_id, grado?: 1, pct?: 0}` → 201 `Conosciute` con `id` = la nuova
  istanza. **Apre un ramo** se la definizione deriva da una skill che il personaggio conosce: l'istanza nasce sotto
  quella della madre. `avvisi` dice se di norma non sarebbe ancora il momento (più rami che cicli chiusi): è
  un'informazione, il ramo si apre lo stesso. 422: non è nel catalogo, è archiviata, la conosce già, è un ramo di una
  skill che non conosce, grado oltre `x`.
- `PATCH /api/abilita/istanze/{id}` `{grado?, pct?, cicli_chiusi?}` → `Conosciute`. 422 se i cicli chiusi scendono
  sotto quello dell'ultima specializzazione.
- `DELETE /api/abilita/istanze/{id}?rami=true` → `Conosciute` con `tolte` = gli id tolti. Toglie l'istanza con le sue
  particolarità; se ha dei rami serve `rami=true`, che toglie anche quelli (409 senza). La definizione resta.
- `POST /api/abilita/istanze/{id}/varianti` (D113) `{abilita_id}` oppure `{nuova: <il corpo di POST /api/abilita>}`
  oppure `{mech, nome?}`, e `contesto_dio?` → 201 `Conosciute` più `abilita_id` (l'abilità concessa). **La variante è una
  fonte**: concede un'abilità del catalogo, passiva o attiva. Con `mech` (ciò che aggiunge alla base, solo effetti,
  interazioni, rider, etichette) nasce l'abilità passiva `nome` (vuoto: «‹Abilità›: variante di ‹personaggio›») che vale
  usando l'abilità dell'istanza. Una sola delle tre (422). Solo incantesimi e miracoli: una skill non ha varianti (422).
  Anche la variante di un miracolo che usa la potenza (D199) o infligge danno: il tipo del danno che aggiunge si
  sceglie fra quelli ammessi dal dio del miracolo (D200, 422 per gli altri; vuoto = il dominio del dio). Una variante che concede un'abilità non si corregge con
  `PATCH /particolarita/{id}` `mech` (422): si corregge l'abilità nel catalogo. La richiesta `variante`
  (`POST /api/richieste-abilita/variante`) ha lo stesso contenuto.
- `POST /api/abilita/istanze/{id}/specializzazioni` (D112) `{abilita_id, contesto_dio?}` oppure `{nuova: <il corpo di
  POST /api/abilita, tipo passiva o attiva, oppure skill: un nodo dell'albero (D396)>, contesto_dio?}` → 201 `Conosciute`
  più `abilita_id` (l'abilità concessa). D396: si concede anche **un nodo dell'albero** dell'abilità del ciclo, una skill
  che deriva da lei (la teoria di una sfera, D392): nasce al grado I sotto l'istanza che chiude il ciclo, è del
  personaggio e conta come il ramo del ciclo; lanciando con lei il grado è quello della sfera padroneggiata più il suo.
  Una delle due, mai tutte e due (422). Serve `grado ≥ x` (422 altrimenti). **Chiude il ciclo**: `cicli_chiusi` + 1;
  l'istanza resta al grado X (D62). 422 se ha già chiuso il suo ciclo, se l'abilità non è una passiva, un'attiva o un nodo
  dell'albero dell'abilità del ciclo, se è archiviata, se il ciclo non ha più un ramo libero (con un nodo). Con `nuova` l'abilità nasce e viene concessa nella stessa transazione: se la
  specializzazione non può nascere, l'abilità non resta nel catalogo.
- `PATCH /api/abilita/particolarita/{id}` `{mech?, contesto_dio?}`: **solo per una variante**. Su una specializzazione →
  422: non si corregge, si toglie (ciò che fa si corregge nel catalogo, sull'abilità che concede).
- `DELETE /api/abilita/particolarita/{id}` → `Conosciute`. Togliere una particolarità non cambia grado né cicli.
  Togliere una specializzazione toglie anche l'istanza dell'abilità che lei teneva in vita.
- `DELETE /api/abilita/istanze/{id}` su un'istanza concessa da una specializzazione → 409: si perde togliendo la
  specializzazione.
- `mech` di una variante: solo `effetti`, `interazioni`, `rider`, `etichette`, almeno uno non vuoto. Ogni altro
  campo della meccanica è rifiutato con 422 («aggiunge alla base e non la riscrive»). Si valida insieme alla base.
  I nomi dei tipi di danno e degli status diventano riferimenti. `contesto_dio`: solo per i miracoli, un testo senza
  effetti.
- 403 per i giocatori, 404 se il personaggio, l'istanza o la particolarità non esistono.

### Istanze multiple, grado nella sfera, potenza per grado, ricariche lunghe (D61–D64, D67, D73)
Riassunto in `docs/migrazione/archivio/D61_D73.md`.

**Più istanze della stessa abilità (D62).** Un personaggio può avere più istanze della stessa definizione.
- `POST /api/characters/{id}/abilita/{istanza_id}/riapprendi` → 201 `{character: Character, istanza_id}`. «Torna ai
  fondamentali»: nasce una nuova istanza della stessa abilità, al grado I, accanto a quella indicata (stessa madre se è
  un ramo). Il giocatore per il suo PG, o il Master. Nessuna approvazione, nessuna condizione sul grado, nessun limite.
  404 se il PG non conosce quell'istanza. 422 se l'istanza è concessa da una fonte, o se il tipo non ha cicli.
- `POST /api/abilita/istanze/{id}/riapprendi` → 201 `Conosciute` con `id` = la nuova istanza. Solo Master, PG e PNG.
- `POST /api/abilita/portatori/{tipo}/{id}` resta per ciò che il personaggio non conosce: 422 «conosce già».
- `POST /api/abilita/istanze/{id}/specializzazioni`: chiude il ciclo e **l'istanza resta al grado X** (`cicli_chiusi`
  + 1; `grado` e `pct` non cambiano). 422 se l'istanza ha già chiuso il suo ciclo.
- `AbilitaConosciuta`, campi nuovi: `istanze` (quante ne ha di quell'abilità), `istanza_n` (quale è, da 1),
  `grado_abilita` (la somma dei gradi delle istanze a X; se nessuna è a X, il più alto), `a_x`, `ciclo_chiuso`,
  `deriva_catena` (lei e le skill da cui deriva, per id). `grado` resta quello dell'istanza. `padroneggiata` = l'abilità
  ha un'istanza a X. `complessivo` = `grado_abilita` dell'abilità di base più quello di ogni ramo. `puo_evolvere` =
  quell'istanza ha chiuso il ciclo, o lo sta chiudendo, senza ancora il suo ramo.
- Un'evoluzione accettata apre il ramo sotto l'istanza indicata dalla richiesta (`risultato.parent_id`).
- Nello scontro e in «Usa abilità» ogni istanza è una voce distinta: `nome` = «Dardo Arcano (2ª istanza)», `grado` =
  `grado_abilita`.

**Paradigma (D64).** `paradigma[].nodi` = i nodi validi: l'abilità richiesta e ogni suo discendente, mai un antenato.
- Skill: lei (con le sue altre istanze) e i suoi rami. Incantesimo: per ogni sfera, la conoscenza e le sue
  specializzazioni. 422 «non la disciplina da cui deriva» se si indica la skill madre per eseguire un ramo.
- Nodo: `{id, abilita_id, nome, parent_id, profondita, grado, grado_istanza, istanze, istanza_n, x, padroneggiato}`.
  `grado` = quello con cui l'abilità si usa scegliendolo (`grado_abilita`); `grado_istanza` = quello dell'istanza.
- Più istanze della stessa abilità scelte insieme contano una volta; abilità diverse si combinano se ciascuna è
  padroneggiata.
- L'uso si registra sui nodi scelti: `usi` cresce su quelli (e sull'incantesimo o sul miracolo usato). Una skill
  eseguita con una sua specializzazione conta sulla specializzazione. `GET /api/abilita/istanze/{id}/usi` elenca gli
  usi registrati su quell'istanza, anche di un'altra abilità eseguita con lei come nodo.
- **Le passive applicate (D84)**: quelle del nodo scelto e di tutti i suoi antenati, con ogni istanza che il
  personaggio ha di quelle discipline. Le specializzazioni dei rami fratelli e dei discendenti non si applicano a
  quell'azione. L'uso si registra solo sul nodo scelto.

**Il grado nella sfera (D63).** Dentro `mech` di un incantesimo:
- `formula.molt: "grado_sfera"` moltiplica il valore per il grado nella sfera; `scaling[].da: "grado_sfera"` aggiunge
  `passo`% per grado. `formula.sfera` / `scaling[].sfera` = la sfera: salvata come `voce:<id>`, in ingresso anche il
  codice o il nome; vuota = l'unica sfera dell'incantesimo.
- 422: più sfere e nessuna indicata; una sfera che l'incantesimo non ha (anche cambiando `sfere`); una sfera che non è
  nel catalogo; un tipo che non è un incantesimo.
- Il valore è il grado del paradigma scelto al lancio per quella sfera; 0 se non è studiata.
- `forge/meta → mech`: `mults.grado_sfera`, `scales.grado_sfera`.

**Potenza dei miracoli (D67).** `potenza = (1 + c × (grado − 1)) × (a + b × Fede)`.
- `potenza_c` in `AbilitaDef`, in `POST` e `PATCH /api/abilita` e nel contenuto della richiesta `miracolo`: ≥ 0, solo
  miracoli; `null` vale 1; 0 = il grado non conta.
- `AbilitaConosciuta.potenza` = `{a, b, c, fede, grado, valore, modificatori?}`; `grado` = `grado_abilita`.
- `Catalogo`: `potenza_c_predefinita: 1`, `anteprima_potenza: {gradi: [1, 5, 10], fedi: [0, 100, 500, 1000]}`.
- Forgia, miracoli: bozza `potenzaC` (vuoto = 1); `computed.power` = `{a, b, c, definita, anteprima: [{fede,
  valore}] (al grado I), per_grado: [{grado, valori: [{fede, valore}]}], valore}`.
- «Cura» è nel catalogo di partenza: miracolo di Luxor, `a = 50`, `b = 0,1`, `c = 1` (D61).

**Ricariche (D73).** `mech.cooldown` = `{valore: 0–9999, unita: "turni" | "minuti" | "ore" | "giorni" | "settimana" |
"mesi" | "anni"}`. Si contano in secondi di tempo di gioco (un mese = 30 giorni, un anno = 360, D315).
- `Character.combat.cooldowns[]` = `{name, turns, abilita_id?, secondi?, lunga?, usi?}`. Con `abilita_id` è la ricarica
  di un'abilità del catalogo (una riga per abilità, D86; `secondi` = tempo di gioco che manca, `lunga` = non è in turni,
  `usi` = gli usi già fatti da quando è partita, D96); senza è un promemoria scritto a mano. Si legge e basta.
- `GET /api/characters/{id}/abilita`: `ricarica` (turni) e `ricarica_secondi` (una ricarica lunga).
- Scontro: `combattenti[..].ricarica_lunga` = `{chiave dell'abilità: secondi}`; a ogni fine turno perde 6 secondi; chi
  salva lo scontro la riporta sul personaggio. `ricarica_reale` non c'è più. `cd` di un'abilità porta l'unità.
- 422 usando un'abilità in ricarica che non ha più usi: «manca ancora 1 giorno di tempo di gioco».
- `POST /api/characters/{id}/combat/reset` e la morte svuotano le ricariche a turni, non quelle lunghe.
- `POST /api/tempo/avanza`, la fine turno e il riposo le fanno scalare; `pronte` porta i nomi di quelle tornate pronte.
- `forge/meta → mech`: `cd_units` (sette unità), `cd_max`.

**La ricarica è dell'abilità (D86).** Tutte le istanze della stessa abilità condividono ricarica, usi e cariche.
- `GET /api/characters/{id}/abilita`: ogni istanza della stessa abilità porta la stessa `ricarica` e lo stesso
  `ricarica_secondi`. `usi_per_ricarica` = quante volte si usa per ricarica (1, salvo un modificatore);
  `usi_fatti` = quante ne ha già usate nella ricarica che sta scorrendo; `usi_disponibili` = quante ne restano adesso.
- `POST /api/characters/{id}/abilita` con un'istanza qualsiasi di un'abilità in ricarica e senza usi → 422 «è in
  ricarica».
- Scontro: `combattenti[..].abilita[..].uso` = la chiave d'uso (`voce:<id>` per le abilità del catalogo; uguale a `id`
  per il resto). `cooldown`, `ricarica_lunga`, `usi`, `cariche`, `contatori` si leggono con quella.
  `usi_ricarica` = `{chiave d'uso: usi già fatti nella ricarica che sta scorrendo}`.
  Ogni abilità con una ricarica porta `usi_per_ricarica` e `usi_disponibili`.
- **Usi per ricarica**: una riga di modificatore `{bersaglio_tipo: "usi_ricarica", abilita_id, tipo, valore}`.
  - Da D112 la porta solo un'abilità passiva (`POST`/`PATCH /api/abilita`). Uno status o una specializzazione la danno
    concedendo quella passiva. Si legge «usando quell'abilità»: se la passiva ha una condizione d'uso, vale quando la
    condizione è vera con l'abilità e i suoi antenati. `sotto_il_nodo` non c'è più.
  - 422: senza `abilita_id`; se l'abilità è una passiva o non esiste; `imposta` sotto 1.
  - Il valore finale è intero, per difetto, mai meno di 1.
- `GET /api/catalogo/modificatori`: `bersagli` ha `usi_ricarica`; `abilita` = `[{id, nome, tipo, archiviata, antenati}]`, le
  abilità che si usano (tutte tranne le passive).

**La ricarica parte dal primo uso (D96) e resta al personaggio (D97).**
- Con più usi per ricarica, il primo uso fatto quando la ricarica non scorre la fa partire. Gli altri usi restano
  disponibili mentre scorre e non la cambiano. Quando finisce tornano tutti.
- Un'abilità è rifiutata (422 «è in ricarica») solo se la ricarica scorre **e** `usi_disponibili` è 0.
- `ricarica` e `ricarica_secondi` si leggono anche quando restano usi: è la ricarica che resta.
- Nel registro, per le abilità con più di un uso: «uso 1 di 2, la ricarica parte», «uso 2 di 2 in questa ricarica».
- La ricarica di un'abilità che il personaggio non possiede più resta e scala con il tempo, con i suoi usi; non
  compare in `combat.cooldowns` finché l'abilità manca. Riprendendo l'abilità si ritrova com'è.
- Scontro: `ricarica_lunga` entra con `usi_ricarica`, e chi salva lo scontro riporta tutti e due sul personaggio.

## Editor del catalogo (`/api/catalogo`, solo master)
Gli editor delle voci che il resto del programma indica per id ([EDITOR_CATALOGO.md](migrazione/EDITOR_CATALOGO.md)):
statistiche, risorse con formule e rigenerazioni, contesti, sfere, domini divini, dei, bestiario. Gli status hanno le
loro rotte sotto `/api/status`, le abilità sotto `/api/abilita`.
- Tutto si indica per id: la statistica o la risorsa di un termine di formula, il contesto di una regola, il dominio di
  un dio, l'altra sfera di un giudizio. Un nome dove serve un id è rifiutato (422).
- Nulla si cancella: `POST …/{id}/archivia` e `POST …/{id}/ripristina`. Una voce archiviata non si propone più; chi la
  usa la conserva.
- `PATCH`: cambiano solo i campi presenti; un campo presente con `null` svuota il valore.
- Ogni risposta, anche dopo una scrittura, è la sezione intera, con `id` = la voce appena creata o modificata.
- Il nome è unico dentro il tipo, altri nomi compresi (D34). 422 con un messaggio leggibile per ogni dato non valido,
  404 se la voce non esiste, 403 per i giocatori.

**Statistiche.** `SezStatistiche = {id?, statistiche: [{id, codice, nome, descrizione, di_sistema, flags, alias,
archiviata, portatori}], flags: [{key, testo}]}`; `portatori` = quante schede la hanno.
- `GET /api/catalogo/statistiche` → `SezStatistiche`, prima le quattro di sistema.
- `POST /api/catalogo/statistiche` `{codice, nome, descrizione?, flags?: ["fede" | "fortuna"], alias?}` → 201.
  Il codice ha da 1 a 10 caratteri senza spazi ed è unico (maiuscole e minuscole non contano).
- `PATCH /api/catalogo/statistiche/{id}` `{codice?, nome?, descrizione?, flags?, alias?}`. **Il codice non cambia**, per
  nessuna statistica: un `codice` diverso da quello che ha è 422 (rimandare lo stesso va bene). È ciò che oggetti,
  titoli e razze scrivono ancora per indicarla. Delle quattro di sistema cambiano solo nome, descrizione e altri nomi:
  flag e archivio no (422).
- Un flag è di una statistica sola (non archiviata): metterlo a una seconda è 422 finché la prima lo tiene.

**Risorse e contesti.** `SezRisorse = {id?, risorse: [RisorsaDef], contesti: [ContestoDef], statistiche: [{id, codice,
nome, di_sistema, archiviata}], personaggi: [{id, nome, risorse: [id]}], aspetti: ["barra", "tacche"],
turno_secondi: 6}`; `personaggi[].risorse` = le risorse del catalogo (non di sistema) che il PG possiede.
- `RisorsaDef = {id, codice, nome, descrizione, colore, aspetto, di_sistema, archiviata, alias, segue_statistica,
  max: Formula, rigenerazioni: [{contesto_id, ogni_secondi, mostra, chiave, etichetta, unita, formula: Formula}], righe}`.
  `Formula = {id, base, fonte, testo, termini: [{stat_id, risorsa_id, ref, molt, div}]}`: `testo` è la formula scritta
  («100 + VIT×15»), `ref` il codice della statistica o della risorsa (solo per mostrarlo).
- `ContestoDef = {id, nome, descrizione, alias, turno_scontro, riposo, riposo_secondi, archiviata, regole}`.
- In una richiesta una formula è `{base, termini: [{statistica_id | risorsa_max_id, moltiplicatore, divisore}], fonte?}`:
  ogni termine indica una statistica **oppure** il massimo di una risorsa, per id; senza termini è un numero fisso
  (D43). Il divisore non è zero; i massimi non possono riferirsi l'uno all'altro in giro (D28).
- `GET /api/catalogo/risorse` → `SezRisorse`.
- `POST /api/catalogo/risorse` `{codice, nome, descrizione?, colore?, aspetto?, segue_statistica?, alias?, max?: formula}`
  → 201. Il codice (lettere maiuscole e cifre, da 1 a 10) non cambia più: è ciò che le meccaniche salvate scrivono.
- `PATCH /api/catalogo/risorse/{id}` `{nome?, descrizione?, colore?, aspetto?, segue_statistica?, alias?, max?}`.
  Le tre di sistema non si archiviano e non seguono una statistica.
- `PUT /api/catalogo/risorse/{id}/rigenerazioni/{contesto_id}` `{base, termini, ogni_secondi, mostra?, etichetta?,
  unita?, fonte?}`: crea o sostituisce la regola della risorsa in quel contesto (una sola per contesto). Può essere
  negativa: la risorsa si disperde (D43). `mostra`: la regola compare fra i valori derivati della scheda; la sua
  `chiave` la sceglie il programma e resta quella. `DELETE` sulla stessa rotta la toglie (404 se non c'è).
- `PUT /api/catalogo/risorse/{id}/personaggi/{pg_id}` dà la risorsa a un PG, dal massimo; `DELETE` gliela toglie. Se la
  risorsa segue una statistica si dà e si toglie anche quella (D37). 422 per una risorsa di sistema o archiviata.
- `POST /api/catalogo/contesti` `{nome, descrizione?, alias?, turno_scontro?, riposo_secondi?}` → 201;
  `PATCH /api/catalogo/contesti/{id}` con gli stessi campi. `turno_scontro: true` ne fa il contesto del turno di scontro
  e lo toglie a chi lo era; `riposo_secondi` con un numero ne fa il contesto del «Riposo del gruppo» con quella durata
  proposta, `null` glielo toglie (D56). Ce n'è uno solo per ruolo.

**Magia.** `SezMagia = {id?, note?, sfere: [SferaDef], domini: [{id, nome, descrizione, alias, archiviata, genitore_id,
genitore, dio_id, dio}], dominio_di_partenza, dei:
[DioDef], giudizi: [{key, nome, tono}], nature: [{key, nome, testo}], concedibili, statistiche_catalogo}` (D137:
`concedibili` e `statistiche_catalogo` come per i titoli; `note` = ciò che una modifica di un dio ha fatto ai devoti).
`dominio_di_partenza` (D157) = l'id del dominio da cui deriva un dio nuovo se non si indica: «Luce» (il dominio di
Luxor, per chiave) se c'è e non è archiviata, altrimenti il primo dominio radice non archiviato, per id; `null` se non
ce n'è.
- `SferaDef = {id, codice, nome, elemento, campo, pura, compat_predefinita, giudizi: {"<id sfera>": "S"|"N"|"W"|"D"},
  nota_compat, metamagia_nome, metamagia_testo, note_gradi, alias, archiviata}`. Per le sfere senza un giudizio
  scritto vale `compat_predefinita`.
- `DioDef = {id, chiave, nome, dominio_id, dominio, epiteto, tono, ambito, voti, affini, alias, archiviata,
  statistiche: StatisticaFonte[], concessioni: Concessione[], devoti: [{tipo: "pg"|"png", id, nome}]}` (D137). Niente
  `originario` (D155): è originario il dio il cui dominio non ha genitore. Anche `GET /api/forge/meta` → `gods[*]` non ha
  più `origin`: è originario chi ha `domain_root` uguale a `domain`.
- `GET /api/catalogo/magia` → `SezMagia`.
- `POST /api/catalogo/sfere` `{codice, nome?, elemento?, campo?, compat_predefinita?, nota_compat?, metamagia_nome?,
  metamagia_testo?, pura?, note_gradi?, alias?, giudizi?}` → 201. La sfera nuova è subito un tipo di danno (D41) e
  riceve la sua skill di conoscenza (D3). Il codice non cambia più.
- `PATCH /api/catalogo/sfere/{id}` con gli stessi campi tranne `codice`. In `giudizi` si toccano solo le sfere
  indicate; `null` torna al giudizio predefinito.
- **D152: i domini sono un albero, uno per dio.** Un dominio nasce solo con il suo dio (non c'è `POST
  /api/catalogo/domini`). `PATCH /api/catalogo/domini/{id}` `{nome?, descrizione?, alias?, genitore_id?}`:
  `genitore_id` = il dominio da cui deriva (`null` = da nessuno); se stesso o un suo discendente → 422. Nelle voci di
  `domini`: `genitore` = il nome del genitore, `dio_id` e `dio` = il suo dio, `risponde_a` = `{id, nome} | null`
  (D475: il dio a cui il dominio risponde per miracoli e devozione, il suo o quello del dominio padre risalendo
  l'albero).
- `POST /api/catalogo/dei` `{nome, dominio, dominio_genitore_id?, epiteto?, tono?, ambito?, voti?: [str], affini?: [key di nature],
  alias?, statistiche?, concessioni?, bonus?}` → 201 (`originario` → 422: il campo non c'è più, D155); `PATCH /api/catalogo/dei/{id}`. La `chiave` la
  sceglie il programma e non cambia. **D137**: `statistiche`, `concessioni` e `bonus` sono ciò che il dio dà, con la
  forma e le regole dei titoli (le righe si mandano tutte; i `bonus` si aggiungono); `modificatori` non vuoto → 422.
  Un cambiamento vale subito per tutti i devoti (D135); la risposta ha `note`.
  **D152**: il dio nasce con il suo dominio: `dominio` = il nome, obbligatorio (D158: mancante o vuoto → 422 «Dai un
  nome al suo dominio…», nessun nome di partenza; il nome di un altro tipo di danno → 422), `dominio_genitore_id` = da
  quale dominio deriva (non indicato: `dominio_di_partenza`, D157; `null`: da nessuno). Nel `PATCH` del dio `dominio_id` diverso dal suo → 422, `null` → 422 (D141: il
  dominio non si toglie né si scambia; si rinomina e si sposta con `PATCH /domini/{id}`).
- **D156**: `POST /api/catalogo/dei/{id}/archivia|ripristina` e `POST /api/catalogo/domini/{id}/archivia|ripristina`
  toccano solo la voce indicata: dio e dominio si archiviano separati. L'editor propone di fare lo stesso con l'altro.
- Una sfera, un dominio e uno status che infligge un danno suo sono tipi di danno: uno nuovo non può prendere il nome
  di un altro (422). Rinominando un dio o un dominio, il nome di prima resta fra gli altri nomi.

**Incontri della Forgia (D68).** Ogni riga di `draft.creatures` può portare `creatura_id` (la specie del Bestiario); senza, vale il nome se è già di una specie. `level` e `rarity` vuoti prendono livello di base e rarità della specie, in anteprima e al salvataggio; scritti, vincono. Nella voce salvata `data.creatures[]` ha `creatura_id` (quando c'è una specie) e `rarity` come chiave della scala; le voci salvate prima, con il nome, si leggono ancora. `GET /api/forge/meta` ha `bestiario` (come in `/api/scontri/candidati`) e `rarities[].chiave`. L'incontro in corso sulla plancia (`live.creatures[].rarity`) e i testi dell'EXP mostrano il nome.

**Bestiario.** `SezBestiario = {id?, note?, creature: [{id, nome, descrizione, livello_base, rarita, alias, stato,
abbozzo, archiviata, esemplari, cavalcabile, statistiche: [{statistica_id, codice, nome, base, crescita}],
concessioni: Concessione[]}], rarita: [{chiave, nome, grado}], crescita: [{chiave, valore}], statistiche: [{id, codice,
nome, archiviata}], concedibili: Concedibili}`. `abbozzo` = nata da un nome scritto in un incontro (D6).
- `GET /api/catalogo/creature` → `SezBestiario`.
- `POST /api/catalogo/creature` `{nome, descrizione?, livello_base?, rarita?, alias?, statistiche?, cavalcabile?,
  concessioni?, taglia?}` → 201 (D407: `taglia` Fragile, Normale o Robusta, la proposta per l'incontro; la sezione
  ha `taglie`); `PATCH /api/catalogo/creature/{id}` (gli stessi campi). `livello_base` e `rarita` `null` = non
  ancora definiti; `rarita` è una di quelle dell'elenco. Modificare un abbozzo lo rende una voce definita.
- D344–D346 (revisione 0074): `statistiche` = `[{statistica_id, base (≥ 0), crescita}]`, le statistiche della specie
  al livello di riferimento (il livello di base; vuoto = 1) e quanto crescono per livello; inviate sostituiscono
  tutte quelle di prima (`[]` = nessuna). `cavalcabile` (bool). `concessioni` = `RigaConcessione[]`, come per ogni
  fonte: le abilità (e il resto) che la specie dà ai suoi esemplari. Una statistica sconosciuta o ripetuta: 422.
- `PUT /api/catalogo/creature/crescita/{rarita}` `{valore (> 0, ≤ 100)}` → `SezBestiario`: il moltiplicatore della
  crescita per livello di quella rarità (una regola, `crescita_<rarita>` in `/api/regole`); 404 per una rarità che
  non c'è.

### Una sola via per creare una voce (D426, D427; solo master)
Scelte tecniche 5400–5419. Le rotte di ogni tipo (qui sopra e nelle sezioni dei tipi) restano come sono.
- `POST /api/catalogo/voci` `{tipo, nome, …}` → 201 `{tipo, id, voce, note}`. `tipo` fra `incantesimo`, `miracolo`,
  `skill`, `passiva`, `attiva`, `oggetto`, `creatura`, `classe`, `razza`, `talento`, `titolo`, `status`, `statistica`,
  `risorsa`, `sfera`, `dio`, `dominio`, `etichetta`, `rarita`, `derivata`. Gli altri campi sono quelli della rotta del
  tipo (`POST /api/abilita` senza `tipo`, `POST /api/catalogo/creature`…), con le stesse regole e gli stessi 422.
  `voce` = la voce creata come la dà l'elenco del suo tipo (per una rarità e una derivata, la riga, e `id` è la chiave).
- **D464–D466 (05/12)**: la rarità (`rarita` o `rarita_id`, di specie, titoli, talenti, classi, oggetti, missioni e
  concessioni, anche nelle rotte di ogni tipo) si scrive con l'id, la chiave o il nome; si salva l'id, e le risposte
  danno `rarita` (la chiave) e `rarita_id`. Un incantesimo senza costo in Mana o ricarica li prende dalla regola anche
  da `POST /api/abilita` e da `PATCH /api/abilita/{id}` quando la meccanica li toglie («gratis» = 0 scritto). Una
  rarità chiede solo il nome (i numeri non scritti sono quelli della precedente: `dalla_regola`, `copiata_da`); uno
  status senza polarità nasce `neutro` (D479: anche quello nato al volo dall'editor delle meccaniche). ~~Un dio nasce
  anche senza `dominio`~~: rivisto da **D475** (revisione 0109), il dio chiede di nuovo `dominio` (422 senza);
  `PATCH /api/catalogo/dei/{id}` con `dominio` → 422 (il dominio si rinomina con i domini). **D478**: una rarità nuova
  copia dalla precedente anche la crescita delle sue specie (`crescita` nel corpo la scrive; `dalla_regola` comprende
  «crescita» se copiata).
- **Un nome al posto di un id**, solo qui: nei campi `oggetto_id` (abilità, status, oggetti), `statistica_id`,
  `risorsa_id`, `risorsa_max_id`, `abilita_id`, `deriva_da_id`, `vale_usando_id`, `variante_di_id`, `status_id`,
  `aggiunge_status_id`, `diventa_id`, `sfera_id`, `sfere`, `dio_id`, `categoria_id` (categoria delle skill),
  `categorie` (degli oggetti), `genitore_id`, `dominio_genitore_id`, `parent_id`/`genitori_ids` (il tipo stesso), a
  ogni profondità (le concessioni, i requisiti, i modificatori dei bonus, l'uso). Nome o altro nome, maiuscole e
  accenti non contano. Nessuna voce → 422 «non è nel catalogo» con le voci simili; più voci → 422 che le elenca con il
  loro id. Si salva sempre l'id. La meccanica (`mech`) accetta i nomi come sempre.
- `oggetto`: anche `statistiche`, `concessioni`, `bonus`, `uso` (come `PATCH /api/catalogo/oggetti/{id}/comportamenti`),
  in una sola transazione.
- `incantesimo` (D427): con `livello_lancio` e una meccanica senza costo in Mana al lancio o senza `cooldown`, costo e
  ricarica vengono dalle regole della magia del livello (`costo_dalla_regola`/`ricarica_dalla_regola` veri: seguono la
  regola quando cambia). Un valore scritto, anche 0, resta del Master.
- `rarita`: `{nome, arma_base_min, molt_creatura, arma_base_max?, fino_al_livello?, valore_oggetto?, chiave?, ordine?}`
  (`valore_oggetto`: D457, revisione 0105); senza chiave,
  dal nome; senza ordine, dopo l'ultima; `crescita?` (D478: senza, quella della precedente). La risposta porta
  `dalla_regola` e `crescita` (D420). `derivata`:
  `{nome, formato, formula, chiave?, …}` (le colonne dell'import); senza chiave, dal nome. Una chiave che c'è già → 422.
- `GET /api/catalogo/voci/tipi` → `{tipi: [{tipo, obbligatori, facoltativi, per_nome}]}`: per ogni tipo ciò che serve e
  i campi che accettano un nome. `obbligatori` comprende ciò che il servizio chiede (il dominio di un dio, D158,
  D475).
- Nelle letture, D427: le definizioni delle abilità portano `regola` = `{costo, ricarica}` delle regole della magia per
  il livello di un incantesimo (None senza livello); quelle del bestiario `scala` = `{livello, rarita, taglia, vita,
  danno, arma: [min, max], dalla_regola}`, i numeri che un esemplare riceve entrando in uno scontro senza numeri scritti
  (ciò che la specie non scrive vale livello 0, la prima rarità, taglia normale).

### Import ed export JSON del catalogo (D355; solo master)
Regole in [REGOLE/import_export.md](migrazione/REGOLE/import_export.md), scelte tecniche 4500–4513.
- `GET /api/catalogo/export` → il catalogo intero, allegato `catalogo-AAAA-MM-GG.json`:
  `{formato: "statisfy-catalogo", versione: 1, esportato_at, voci: [{tipo, sottotipo?, nome, id, descrizione, stato,
  x_ciclo, alias: string[], dati?: {colonna: valore}, righe?: {tabella: riga[]}}], combinazioni_status: [{status_a_id,
  status_b_id, risultato_id}], regole: {chiave: numero}, rarita: [{chiave, nome, ordine, arma_base_min, arma_base_max,
  molt_creatura, fino_al_livello, valore_oggetto?}], derivate: [{chiave, nome, formato, fonte, ordine, prima_delle_rigenerazioni,
  solo_flag, parametri, tetto, formula, testo, coda_formula, coda_spiegazione, nota}], tabelle: [{chiave, nome,
  righe}]}` (rarità e derivate dalla revisione 0101, D412, D413; le tabelle di nomi dalla 0106, D462: per chiave come le
  regole; la formula di una derivata è l'albero di `app/derivate.py`; le righe di una tabella hanno i campi del suo
  schema, `app/tabelle_nomi.py`). Una colonna che indica una voce vale `{tipo, sottotipo?,
  nome, id}`; una formula `{base, fonte, termini: [{statistica_id, risorsa_max_id, moltiplicatore, divisore}]}`; dentro
  la meccanica `voce:<id>` e `status_id` valgono `{"$voce": rif, "$forma"?: "voce:" | "#voce:"}`. Niente organizzazioni
  (`regno`), PG, PNG, istanze, scontri, missioni.
- `POST /api/catalogo/import` (multipart: `file`; `modo` = `aggiorna` (predefinito) | `salta`; `applica` = `false`
  (predefinito) | `true`) → `Rapporto`: `{applicato, modo, contatori: {crea, aggiorna, invariata, salta, errore,
  abbozzi, non_trovate, regole, combinazioni, errori, rarita, derivate, tabelle}, voci: [{tipo, sottotipo?, nome, esito, cambia: string[],
  errori: string[]}], abbozzi: [{tipo, sottotipo?, nome, da}], non_trovate: [...], regole: [{chiave, esito, da, a}],
  rarita: [{chiave, esito}], derivate: [{chiave, esito}], tabelle: [{chiave, esito}], errori: string[]}`. Le rarità,
  le derivate e le tabelle di nomi (D462) si creano o si aggiornano per chiave, mai si tolgono; una tabella che il
  programma non conosce, un campo che il suo schema non ha o che manca, un elenco vuoto: errore; le rarità si scrivono prima delle voci, che le indicano. Una formula fuori
  dalla grammatica, una rarità con una chiave non valida: errore. Senza `applica` è la prova a secco: non scrive nulla. Con `applica` scrive tutto in una
  transazione sola, solo se `errori` è vuoto (altrimenti `applicato: false` e nulla cambia). I nomi si risolvono in id
  per tipo, nome e alias (l'`id` del file non si usa); una voce indicata che non c'è nasce abbozzo; un campo assente
  non si tocca, un elenco di `righe` presente diventa quello del file. Una riga già data a un personaggio (una
  concessione con consegne) non si cambia né si toglie: errore della voce. 422 per un file che non è JSON, di un altro
  formato o di un'altra versione; 413 oltre 6 MB; 403 per i giocatori.

## Modificatori (passo 8; D17, D25, D27, D33)

Un modificatore è una riga: chi lo concede cambia **un** bersaglio. Tutto per id.

> **Da D113** una riga di modificatore si scrive su un'abilità passiva (`POST`/`PATCH /api/abilita`, oppure il
> `bonus` di una fonte, che crea la passiva) o **su uno status** (`modificatori` di `POST`/`PATCH /api/status`: lo
> status agisce in proprio). Titoli, talenti, classi e razze non ne portano: un bonus fisso a una statistica è una
> riga di `statistiche` (sezione «D113»). Le specializzazioni concedono un'abilità.

**Una riga in ingresso**:

| Campo | Note |
|---|---|
| `id` | facoltativo: la riga che si corregge. Senza, nasce una riga nuova. Le righe non più mandate spariscono. |
| `bersaglio_tipo` | `statistica`, `derivata`, `risorsa_max`, `potenza`, `usi_ricarica` (D86), `costo`, `intensita_status` (D112), `contributo` (D113 §5) |
| `statistica_id` | con `statistica`; con `contributo`, obbligatorio: la statistica il cui contributo cambia in **ogni** formula che la legge (codice o dati: derivate, massimi, rigenerazioni) |
| `risorsa_id` | con `risorsa_max`; con `costo` è facoltativo (vuoto = ogni costo dell'azione) |
| `status_id` | con `intensita_status`, obbligatorio: lo status di cui cambia l'intensità quando un'azione lo applica (vale anche per i suoi derivati) |
| `derivata`, `parametro` | con `derivata`: la chiave dell'elenco chiuso; `parametro` vuoto = il valore finale. Con `contributo`: `parametro` obbligatorio, `fattore` (parte da 1) o `divisore` (parte da quello della formula); `imposta` divisore 0 → 422 |
| `abilita_id` | con `potenza`: un miracolo; vuoto = tutti i miracoli. Con `usi_ricarica`: l'abilità, obbligatoria |
| `tipo` | `imposta`, `somma`, `aumenta` (punti percentuali) |
| `valore` | numero. Vuoto (D112, su ogni passiva): vale l'intensità di chi concede l'abilità, cioè l'istanza dello status oppure `parametri.valore` della concessione |

`fonte` non c'è più (D113 §2, revisione `0037`). Se una riga è un effetto **in corso** o **permanente** non si manda:
lo decide chi la porta (uno status = `in_corso`, ogni altra voce = `permanente`). Fra due `imposta` prevale l'effetto
in corso; fra due dello stesso tipo l'ultimo attivato («un effetto in corso prevale su uno permanente»).

**Una riga in uscita** aggiunge `effetto` (`permanente` | `in_corso`), i nomi (`statistica`, `risorsa`: il codice; `abilita`: il nome; `status`: il nome, con `status_id`) e `testo` («STR −10%», «Costo dell'azione (MP) −10», «Intensità di «Veleno» applicato +20%»).

- `GET /api/catalogo/modificatori` (solo master): ciò che serve a un editor.
  - `tipi`, `bersagli`: gli elenchi chiusi, `{v, nome}` (`bersagli` comprende `contributo`).
  - `contributo: {parametri: [{nome: "fattore", predefinito: 1}, {nome: "divisore", predefinito: null}]}` (D113 §5).
  - `derivate`: `[{chiave, nome, parametri: [{nome, predefinito}]}]`.
  - `statistiche`, `risorse`: `[{id, codice, nome, archiviata}]`; `miracoli`: `[{id, nome, archiviata}]`;
    `abilita`: `[{id, nome, tipo, archiviata, antenati}]` (per `usi_ricarica`, D86); `status`: `[{id, nome, archiviata}]`
    (per `intensita_status`, D112); `etichette`: `[{id, nome, archiviata}]` (D477, per `contro_etichetta_id`).
  - D476, D477 (revisione 0109): `bersagli` comprende `rigenerazione` (con `risorsa_id`: «Regen MP +3»); ogni riga
    accetta `contro_etichetta_id` (un'etichetta: vale solo contro un bersaglio che la porta; il testo aggiunge
    «contro «Non-morto»»; in uscita anche `contro`, il nome). Un'etichetta che non c'è → 422.
  - `in_azione: {bersagli: [...], derivate: [...]}` (D112): i valori che un'azione legge per chi agisce. Serve
    all'avviso dell'editor: nulla è rifiutato. La chiave `specializzazione` non c'è più. Da D113 `bersagli` comprende
    `contributo` e `derivate` comprende `bonusFortuna`.
- **Status** (D113): `POST /api/status` e `PATCH /api/status/{id}` accettano `modificatori` (le righe dello status,
  tutte); `bonus` e `comportamenti` → 422. Ogni status in risposta ha `modificatori` (i suoi) e
  `modificatori_ereditati` (degli antenati, con `da_id`).
- **Tetto (D116)**: una riga sul parametro `tetto` di `critico` o `blocco` si accetta da qualunque fonte; resta 422 solo
  un tetto `imposta` a 0 o meno. L'editor avvisa («questa abilità / questo status supera un limite del gioco»).
- **Specializzazioni** (D112): non accettano `modificatori` né `mech`. Concedono un'abilità; le righe sono di quella.
- **Richiesta di specializzazione** (D112): il contenuto è `{istanza_id, abilita_id, nuova, contesto_dio}`.

**La spiegazione di un calcolo** (`explain`, D17) compare dove un modificatore tocca un numero:

- `Character.stats[].modificatori`, `Character.derived[].modificatori`, `Character.abilita[].potenza.modificatori`;
- forma: `{base, valore, applicati: [...], scartati: [...]}`; ogni voce `{nome, tipo, effetto_tipo, valore, effetto, origine, origine_id, parametro?, motivo?, condizione?}`. `effetto` è il testo («= 50»), `effetto_tipo` = `permanente` | `in_corso` (D113 §2, al posto di `fonte`);
- `origine`: `abilita` (una passiva, anche concessa da uno status: `concessa_da_tipo: "status"`), `status` (una riga dello status stesso, D113: `nome` è lo status, con gli stack, «Debolezza post-mortem ×2»; nessuna `concessa_da`), `istanza_status` (lo status «Modifica»), `voce` (una riga di `statistiche` di una fonte, D113 §3: «Fortuna (titolo Re dei Giochi) +10», con `concessa_da`, `vincolata`), `scheda` (colonne «Titoli» e «Oggetti», bonus degli oggetti). `specializzazione` non c'è più (D112);
- `Character.derived[].contributi` (D113 §5): i termini della formula; un contributo cambiato si legge anche nella spiegazione della derivata («Re dei Giochi: fattore = 2»);
- `condizione: {abilita_id, nome}` (D112): c'è quando la riga viene da una passiva con una condizione d'uso. Se la condizione non è vera la voce sta fra gli `scartati`, con `motivo` = «vale solo usando «…» o un suo discendente»;
- senza modificatori il campo non c'è;
- chi non è il Master legge «Effetto nascosto» al posto del nome di uno status nascosto (D53).

`Character.totals`, `stats[].total`, `derived[].value`, `risorse[].max` e `resources` sono già i valori modificati. `resources` non supera mai il massimo.

A scontro aperto, a ogni azione le statistiche di combattimento, i massimi e la rigenerazione dei PG si rileggono dalla scheda.

## Titoli e concessioni (`/api/titoli`, passo 9; D6, D9, D18, D21, D59; solo master)

**Il catalogo** (Mondo → Catalogo → Titoli).

- `GET /api/titoli` → `{titoli: Titolo[], rarita: [{chiave, nome, grado}], concedibili: {modi: [{v, nome}], abilita: [{id, nome, tipo, x, archiviata}], status: [{id, nome, archiviata}]}, statistiche_catalogo: [{id, codice, nome, archiviata}]}`.
  - `Titolo = {id, nome, descrizione, rarita (chiave|null), rarita_nome, unico, alias[], stato, archiviata, statistiche: StatisticaFonte[], concessioni: Concessione[], possessori: [{id, nome}]}`.
  - `Concessione = {id, fonte_id, oggetto_id, oggetto (nome), oggetto_tipo ("abilita"|"status"), oggetto_sottotipo, archiviato, vincolata (bool), parametri, modificatori (le righe della passiva concessa), testo}`. **Un titolo non ha `modificatori`** (D82): un bonus fisso è in `statistiche` (D113 §3).
- `POST /api/titoli` `{nome, descrizione?, rarita?, unico?, alias?, statistiche?, concessioni?: [{id?, oggetto_id, vincolata?, parametri?}], bonus?: [{nome?, vincolata?, modificatori: Riga[]}]}` → 201, il catalogo con `id`. `modificatori` non vuoto → 422 (D82). `statistiche` come nella sezione «D113».
  - `rarita`: una chiave di `rarita`, o vuota (= non ancora definita). Le righe del `bonus` come per una passiva.
  - `parametri`: per un'abilità `{grado}` (1 … il grado che chiude il ciclo); per uno status `{stack, valore, durata_s}` (`durata_s` solo se non è vincolata; vuota = perenne). Altre chiavi → 422.
- `PATCH /api/titoli/{id}` → il catalogo con `id` e `note` (ciò che il Master è bene sappia, per esempio un'abilità di tratto che a qualcuno non si è potuta dare). Le righe si mandano tutte. Cambiare le concessioni riallinea subito chi possiede il titolo. `unico: true` con più di un possessore → 422.
- `POST /api/titoli/{id}/archivia` · `POST /api/titoli/{id}/ripristina`. Un titolo archiviato non si dà; chi lo ha lo tiene.

**I titoli di un PG.**

- `POST /api/titoli/pg/{char_id}` `{titolo_id}` → 201 `{character: Character, note: string[]}`. 422: titolo archiviato, già posseduto, unico con un altro possessore (lo rifiuta anche il database, `pg_titolo.unico_blocco`).
- `DELETE /api/titoli/pg/{char_id}/{titolo_id}` → `{character, note}`.
- **D282, anche a un PNG**: `POST /api/titoli/png/{npc_id}` `{titolo_id}` → 201 `{npc: Npc, note}`; `DELETE /api/titoli/png/{npc_id}/{titolo_id}` → `{npc, note}`. Un titolo unico resta unico fra PG e PNG. I possessori del catalogo hanno `tipo` («pg» / «png»); `Npc` porta `titoli` e `classi`.
- Con il titolo: le sue `statistiche` entrano nella funzione unica come `somma` permanenti, `origine: "voce"`, e formano la colonna `titoli` (una riga vincolata finché lo possiede; una non vincolata è un dono consegnato all'acquisizione, che resta).
- **Tratti**: un'abilità concessa compare in `Character.abilita` con `concessione_id` e `concessa_da: {concessione_id, fonte_id, fonte, fonte_tipo}`; non si toglie con `DELETE /api/abilita/istanze/{id}` (422), sparisce togliendo il titolo. Uno status concesso compare in `Character.status` con `id: null` e `tratto: {…}`, perenne. **Dotazioni**: arrivano una volta, al momento in cui il titolo viene dato, e restano.
- Le passive del catalogo portano modificatori: `GET /api/abilita` dà `modificatori` per ogni abilità; `POST`/`PATCH /api/abilita` accettano `modificatori` solo per il tipo `passiva` (altri tipi → 422).

**Avvisi** (D9): quando scade uno status con il flag `avvisa_scadenza` (fuori dagli scontri o a fine turno) nasce una richiesta `kind: "avviso"`, autore il sistema, per il Master. Si chiude come le altre.

**Rarità** (SCHEMA §10): `GET /api/rules` → `rarita: [{chiave, nome, grado}]`; `rarities[]` ha in più `chiave`. Il bestiario (`/api/catalogo/creature`) salva e restituisce la chiave (`rarita`) con `rarita_nome`; la risposta ha `rarita: [{chiave, nome, grado}]`.

## Talenti (`/api/talenti`, passo 10; D6, D18, D59; solo master)

**Il catalogo** (Mondo → Catalogo → Talenti). Nasce vuoto: i talenti scritti sulle schede non si convertono.

- `GET /api/talenti` → `{talenti: Talento[], rarita: [{chiave, nome, grado}], concedibili, statistiche_catalogo}` (come per i titoli).
  - `Talento = {id, nome, descrizione, rarita (chiave|null), rarita_nome, alias[], stato, archiviata, statistiche: StatisticaFonte[], concessioni: Concessione[], possessori: [{tipo: "pg"|"png", id, nome, rarita, rarita_nome}]}`.
  - `descrizione` è l'effetto del talento (D18). `statistiche` e `concessioni` sono facoltative e sono le stesse dei titoli: senza, il talento non fa nulla in automatico.
- `POST /api/talenti` `{nome, descrizione?, rarita?, alias?, statistiche?, concessioni?: [{id?, oggetto_id, vincolata?, parametri?}], bonus?: [{nome?, vincolata?, modificatori: Riga[]}]}` → 201, il catalogo con `id`. 422: nome già usato da un talento (anche come altro nome), `rarita` che non è una chiave, righe non valide.
- `PATCH /api/talenti/{id}` → il catalogo con `id` e `note`. Cambiano solo i campi presenti; le righe si mandano tutte. Vale subito per chi lo possiede (D6). La rarità della definizione non tocca quella a cui ciascuno lo possiede. 404 se non esiste.
- `POST /api/talenti/{id}/archivia` · `POST /api/talenti/{id}/ripristina`. Un talento archiviato non si dà; chi lo ha lo tiene.

**I talenti di un PG o di un PNG (D143).** Le stesse rotte con `pg` o `png` al posto del tipo: per un PG la risposta
porta anche `character`, per entrambi `talenti` (ciò che possiede adesso, come `Character.talenti`) e `note`. Una
creatura non ha talenti.

- `GET /api/talenti/{pg|png}/{id}` → `{talenti, note: []}`.
- `POST /api/talenti/png/{npc_id}`, `PATCH /api/talenti/png/{npc_id}/{talento_id}`, `DELETE /api/talenti/png/{npc_id}/{talento_id}`: come per il PG, con `{talenti, note}`. 404: PNG che non esiste.
- `POST /api/talenti/pg/{char_id}` `{talento_id, rarita?}` → 201 `{character: Character, talenti, note: string[]}`. `rarita` = quella a cui il PG lo possiede: se il campo manca vale quella della definizione, `null` = non definita. 422: talento archiviato, già posseduto, rarità che non è una chiave. 404: PG o talento che non esiste.
- `PATCH /api/talenti/pg/{char_id}/{talento_id}` `{rarita}` → `{character, talenti, note}`: cambia la rarità a cui lo possiede.
- `DELETE /api/talenti/pg/{char_id}/{talento_id}` → `{character, talenti, note}`.
- Con il talento: le sue `statistiche` entrano nella funzione unica come `origine: "voce"` (effetto permanente). Non entrano nella colonna `titoli`: si leggono nella spiegazione del totale.
- Concessioni come per i titoli; `concessa_da.fonte_tipo` e `tratto.fonte_tipo` valgono `"talento"`. **D76**: `POST /api/talenti/pg/{id}` senza `rarita` (o `null`) = quella della definizione; sotto quella → 422; definizione senza rarità e `rarita` mancante → 422. `PATCH /api/talenti/pg/{id}/{talento_id}` `{rarita}`: mai sotto, mai vuota (422).

## Classi e razze (`/api/classi`, `/api/razze`, `/api/richieste-catalogo`; passo 11; D6, D13, D18, D59)

**Il catalogo delle classi** (Mondo → Catalogo → Classi; solo master).

- `GET /api/classi` → `{classi: Classe[], rarita, concedibili, statistiche_catalogo}` (come per i titoli).
  - `Classe = {id, nome, descrizione, parent_id, madre (nome), rarita (chiave|null), rarita_nome, scelta_creazione: bool, ruolo, atmosfera, adatto_a, colore, icona, alias[], stato, abbozzo, archiviata, statistiche: StatisticaFonte[], concessioni: Concessione[], ereditati: {concessioni, statistiche}, possessori: [{id, nome}]}`.
  - `scelta_creazione` = si può scegliere creando un personaggio: una proprietà della classe, come la rarità.
  - **D486: come si presenta a chi la sceglie**: `ruolo` (≤ 40), `atmosfera` (≤ 200), `adatto_a` (≤ 200), `colore` (`#rrggbb`), `icona` (una di `icone`, che il catalogo `GET /api/classi` dà); `""` o null = non scritto. 422: colore che non è `#rrggbb`, icona sconosciuta, testo troppo lungo. `ereditati` = le concessioni e le statistiche vincolate delle classi madri.
  - **D83: una classe non ha flag né modificatori.** Ciò che dà a chi la possiede sono le statistiche e le concessioni. Una classe di incantatori concede la passiva «Incantatore» (un'abilità con il flag `incantatore`).
- `POST /api/classi` `{nome, descrizione?, parent_id?, rarita?, scelta_creazione?, ruolo?, atmosfera?, adatto_a?, colore?, icona?, alias?, statistiche?, bonus?, concessioni?}` → 201, il catalogo con `id`. 422: nome già usato (anche come altro nome), rarità che non è una chiave, madre che non c'è, `flags` o `modificatori` non vuoti (D82, D83; lo stesso per razze, titoli e talenti).
- `PATCH /api/classi/{id}` → il catalogo con `id` e `note`. Cambiano solo i campi mandati. Una madre che è la classe stessa o una sua specializzazione → 422. Vale subito per chi la possiede, anche attraverso una specializzazione.
- `POST /api/classi/{id}/archivia` · `POST /api/classi/{id}/ripristina`.
- Per ogni account: `GET /api/classi/creazione` → `[{id, nome, descrizione, ruolo, atmosfera, adatto_a, colore, icona, equip: string[], concede: string[]}]` (D486: `ruolo`… `icona` = come la classe si presenta; `equip` = i nomi degli oggetti che concede) (`concede` = i testi delle statistiche e delle concessioni; le classi con `scelta_creazione` vero, non archiviate); `GET /api/classi/scelte` → `[{id, nome, madre, alias}]`.

**Le classi di un PG** (solo master). `ClassePosseduta = {id, classe_id, nome, descrizione, parent_id, madre, rarita, rarita_nome, archiviata, livello_ottenuta, acquisita_at, attuale, statistiche, concessioni}` (statistiche e concessioni con le vincolate ereditate, ognuna con `ereditata` e `vale`). L'ultima dell'elenco è l'attuale.

- `POST /api/classi/pg/{char_id}` `{classe_id | nome, livello?}` → 201 `{character, note, classe_id, creata}`. Con `nome` (creazione al volo, D6) vale la classe con quel nome o altro nome; se non c'è nasce come abbozzo (`creata: true`). Senza `livello` vale quello di adesso. 422: tutti e due o nessuno fra `classe_id` e `nome`, classe archiviata, già acquisita.
- `PATCH /api/classi/pg/{char_id}/{classe_id}` `{livello}` · `DELETE /api/classi/pg/{char_id}/{classe_id}` → `{character, note}`.
- **D282, anche a un PNG**: `POST /api/classi/png/{npc_id}` `{classe_id | nome, livello?}` → 201 `{npc: Npc, note, classe_id, creata}` (senza `livello` quello del PNG); `PATCH /api/classi/png/{npc_id}/{classe_id}` `{livello}` · `DELETE /api/classi/png/{npc_id}/{classe_id}` → `{npc, note}`.
- Concessioni come per i titoli (`concessa_da.fonte_tipo` = `classe` o `razza`). **D80**: le vincolate valgono per la classe attuale e le sue madri; le non vincolate di ogni classe acquisita sono state consegnate e restano. `Character.classi[].concessioni` porta di ognuna `ereditata` (viene da una madre) e `vale` (vale adesso). `ereditati` di una classe: `{concessioni}` con le sole vincolate.
- **D83**: `computed.char.mage` del wizard dell'incantesimo (`POST /api/forge/preview`, `kind: "spells"`) è vero se il PG possiede un'abilità con il flag `incantatore`, da qualunque fonte. Non guarda la classe.

**Le razze** (Mondo → Catalogo → Razze; solo master).

- `GET /api/razze` → `{razze: Razza[], concedibili, statistiche_catalogo}`; `Razza = {id, nome, descrizione, alias[], stato, abbozzo, archiviata, di_partenza, statistiche: StatisticaFonte[], concessioni, possessori: [{id, nome, tipo: "pg"|"png"}]}`. `di_partenza` (D538) = la razza con cui nasce ogni PG, al più una: `true` in `POST` o `PATCH` la toglie alle altre; 422 su una archiviata.
- `POST /api/razze` `{nome, descrizione?, alias?, statistiche?, bonus?, concessioni?, di_partenza?}` (`modificatori` non vuoto → 422) · `PATCH /api/razze/{id}` · `POST /api/razze/{id}/archivia` · `/ripristina`.
- Per ogni account: `GET /api/razze/scelte` → `[{id, nome, alias}]`.
- `PUT /api/razze/pg/{char_id}` `{razza_id | nome}` oppure `{}` → `{character, note, creata}`. Una sola razza: la nuova prende il posto di quella di prima; `{}` la toglie. Con `nome` come per le classi.
- `PUT /api/razze/png/{npc_id}` → `{npc, note, creata}`.

**La richiesta `voce_catalogo`** (D6: i giocatori scelgono o propongono; ogni account).

- `GET /api/richieste-catalogo/tipi` → `{tipi: [{tipo, nome, si_da, madre, codice, livello}]}`: i tipi di voce che si
  propongono, con i loro pezzi (pacchetto B, D6): classe, razza, titolo, talento, statistica, risorsa, status, oggetto,
  creatura, sfera, contesto, categoria di skill, categoria di oggetti. La razza solo al Master (D538): un giocatore non
  la vede qui e `POST` risponde 422. Non le abilità (hanno le loro richieste), il dio
  (D158) né il dominio (D152).
- `POST /api/richieste-catalogo` `{tipo, voce_id? | nome?, descrizione?, codice?, parent_id?, pg_id?, livello?, motivazione?}` → 201 `Ticket`.
  - `voce_id` = una voce che il catalogo ha già (serve `pg_id`); `nome` = una voce da creare. `parent_id` solo per un
    tipo con una madre, `codice` solo (e sempre, per una voce nuova) per un tipo che lo chiede, `livello` solo per un tipo
    che si ottiene a un livello, `pg_id` solo per un tipo che si dà a un personaggio (422 altrimenti).
  - Il giocatore per un suo PG (altrimenti 404); una voce che non si dà a un personaggio la propone per il catalogo.
    422: nome già nel catalogo (fra nomi e altri nomi), voce archiviata o di un altro tipo, il PG la ha già.
- `GET /api/richieste-catalogo/{ticket_id}/contesto` → `{tipo, nome_tipo, pezzi: {si_da, madre, codice, livello}, righe:
  [[etichetta, valore]], avviso, voci: [{id, nome}], madri: [{id, nome}], classi (= madri, il nome di prima)}`.
- L'esito passa da `POST /api/tickets/{id}/decisione`. Accettata: la voce nasce (se è nuova) e il PG la riceve; `esito.risultato = {tipo, voce_id, nome, creata, pg_id, pg, note}`. Per collegarla a una voce che c'è già: `accettata_modificata` con `contenuto: {tipo, voce_id, pg_id}`.

**Forgia**: salvando una voce `classes` o `races` nasce la classe o la razza del catalogo; la voce ne porta l'id in `classe_id` / `razza_id`. `GET /api/forge/meta`: `classes` e `races` sono i nomi dei due cataloghi.

## Concessioni vincolate e bonus come passive (D69, D76, D80, D82)

Vale per titoli, talenti, classi e razze. Dettagli in `docs/migrazione/archivio/D80_D82.md`.

- **Una concessione** è `{id?, oggetto_id, vincolata?: bool (predefinito false), parametri?}`. `modo` non c'è più: mandarlo → 422.
  - `vincolata: true` = vale solo finché il personaggio ha la fonte (per una classe: finché è la classe attuale, lei o una sua specializzazione). Si calcola in lettura.
  - `vincolata: false` = consegnata quando riceve la fonte, e resta sua. Aggiunta dopo, viene consegnata anche a chi la fonte la ha già; tolta, ciò che è stato consegnato resta.
- **Una fonte non ha `modificatori`**: né nel corpo (non vuoto → 422, con l'aiuto «Per un bonus fisso a una statistica usa «statistiche»») né nella risposta. Un bonus fisso è una riga di `statistiche` (D113 §3, sezione «D113»); ogni altro bonus è un'abilità passiva concessa.
- **`bonus`** nei corpi di `POST` e `PATCH` di `/api/titoli`, `/api/talenti`, `/api/classi`, `/api/razze`: `[{nome?, vincolata?, modificatori: Riga[]}]` (al più 20). In una chiamata e una transazione nasce l'abilità passiva (`nome`, o un nome proposto) con quelle righe, e la concessione che la dà. Si **aggiunge** alle concessioni. Le righe sono quelle dell'editor di una passiva (§ Modificatori).
- **`concessa_da`** su `Character.abilita[]`: `{concessione_id, fonte_id, fonte, fonte_tipo, vincolata}` oppure `null`. C'è anche per un'abilità del personaggio che una fonte che detiene gli ha consegnato (`vincolata: false`, `concessione_id` dell'istanza `null`). Solo un'istanza con `concessione_id` non si toglie a mano.
- **Spiegazione di un numero** (`modificatori.applicati[]`, `scartati[]`): una passiva concessa porta `concessa_da` (nome della fonte), `concessa_da_id`, `concessa_da_tipo`, `vincolata`; `origine` è `"abilita"`. Da D113 `"voce"` torna per le righe di `statistiche` di una fonte.
- **Tetto (D69, D116)**: `GET /api/catalogo/modificatori` elenca il parametro `tetto` per `critico` e `blocco`. Una riga `{bersaglio_tipo: "derivata", derivata: "critico"|"blocco", parametro: "tetto", tipo, valore}` è accettata da qualunque fonte (D116: niente più «lo cambia solo un talento»). `imposta` a 0 o meno → 422.
- **Scontro**: un combattente PG porta `tetti: {critico, blocco}`; il motore non li supera.

## Le fonti del mondo e i rami proposti (`/api/fonti`, D515 blocco 2, revisione 0127; solo master)

Un'organizzazione (`regno`), un rango (`rango`), un possedimento (`possedimento`), un tipo di possedimento
(`tipo_possedimento`) e un contesto (`contesto`, l'attività di D510) concedono come ogni fonte
(`app/fonti_mondo.py`). La fonte si indica in modo generico: il tipo e l'id. Chi la detiene: i membri, chi tiene il
rango, chi vive (`vale_se: "vive"`) o si trova (`"si_trova"`) nel luogo o in un luogo di quel tipo (oggi i PNG), chi
è nell'attività mentre il tempo passa (`POST /api/tempo/avanza`, lo scontro). Di partenza un rango e un contesto
propongono `vincolata`, gli altri no: lo dice ogni concessione. Le non vincolate si consegnano una volta per
personaggio (salvo `limite_consegne`). Le concessioni arrivano e si allineano quando cambiano membri, rango, «Vive a»,
«Si trova a», il tipo del possedimento, e mentre il tempo passa in un contesto.

- `GET /api/fonti/tipi` → `{tipi: [{tipo, nome}]}`.
- `GET /api/fonti/{tipo}/{id}/concessioni` → `{fonte: {tipo, id, nome, tipo_nome}, stati: [{vale_se, nome}],
  vincolata_proposta, concessioni: Concessione[], concedibili, note: []}`; 404 se il tipo non si scrive da qui o l'id
  non è di quel tipo.
- `PUT /api/fonti/{tipo}/{id}/concessioni` `{concessioni?: Riga[], bonus?: Bonus[]}` → come `GET`, con `note`. Le
  righe come in «Concessioni vincolate» (più `vale_se` per un luogo); 422 con il motivo.
- `POST /api/fonti/rami/bozza` `{fonte: {tipo, id}, deriva_da_id}` → `ContenutoRamo` (non scrive nulla): «Proponi un
  ramo», il nome proposto («Forgia: Frostland») e la concessione come la propone la fonte.
- `POST /api/fonti/rami` `{rami: ContenutoRamo[] (1–20), prova?: bool, autore?: "master"|"modello"}` → `{prova,
  richieste: [{ticket_id, titolo, testo, contenuto}]}`. `ContenutoRamo` = `{nome, descrizione?, deriva_da_id (una
  skill), categoria_id?, fonte: {tipo, id}, concessione?: {vincolata?, grado?, vale_se?, limite_consegne?}}`. **Tutto o
  niente** (422 «Ramo 2 di 3: …»: nessuna richiesta nasce); con `prova` si controlla e si mostra, poi si annulla
  (`ticket_id` vuoto). Ogni ramo apre una richiesta di decisione `ramo` (D13): accettata (anche modificata) con
  `POST /api/tickets/{id}/decisione`, nasce la skill (deriva da `deriva_da_id`; un abbozzo se non ha descrizione) e la
  fonte la concede (→ `risultato: {abilita_id, nome, deriva_da_id, fonte, concessione_id, note}`). È il contratto con
  cui un assistente, o domani un LLM, propone i rami (D496): nessun LLM nel programma.
- `GET /api/fonti/rami/vocabolario` → `{skill: [{deriva_da_id, nome, categoria_id, x, rami}], categorie:
  [{categoria_id, nome}], tipi_fonte: [{tipo, nome, stati, vincolata_proposta}], fonti: [{tipo, id, nome, concede}],
  regole}`.
- **Le consegne arrivano a schermo** (blocco 3): `POST /api/organizzazioni/{oid}/membri`, `PATCH …/membri`,
  `POST …/membri/esce`, `PATCH /api/png/schede/{id}` (con `possedimento_id`), `PUT /api/png/schede/{id}/si-trova` e
  `PATCH /api/regni/possedimenti/{pid}` (il tipo) rendono anche `note: string[]`, le consegne che il cambio ha portato
  («Marta riceve «Trattare»»; vuoto se nessuna). Le raccoglie `fonti_mondo.cambio`, le legge `fonti_mondo.note_raccolte`.

## I preset dei PNG (`/api/preset`, D515 blocco 3, P-6; solo master)

L'editor di Mondo → Catalogo → Preset. Un preset è una voce del catalogo (tipo `preset`); tutto per id.

- `GET /api/preset` → `{preset: Preset[], etichette, spunti: [{id, nome, etichette: [id]}], pezzi (abilità, oggetti,
  status fra cui scegliere, `{id, nome, tipo}`), ambiti: [{id | regno_id | possedimento_id, nome, tipo}], telaio: {rose, elenchi, testi, scale,
  statistiche, atteggiamenti, gradi, campi, conta, mestiere}}`. `Preset = {id, nome, alias, descrizione, archiviata,
  stato, aspetto_id, aspetto, eredita_id, eredita, base, dati, fonti: {campo: "FONTE …"|"PROPOSTA …"}, pezzi: [{voce_id,
  nome, tipo, elenco, modo: "aggiungi"|"solo"|"togli", gruppo, peso, probabilita, grado_min, grado_max, quantita_min,
  quantita_max}], ambiti: [{voce_id?, regno_id?, possedimento_id?, nome}], nati}`.
- `POST /api/preset` `{nome, descrizione?, aspetto_id?, eredita_id?, base?, dati?, fonti?, pezzi?, ambiti?}` → 201
  `{id, note, …come GET}`; `PATCH /api/preset/{id}` (solo i campi presenti; `pezzi` e `ambiti` si mandano interi) →
  `{id, note, …}`. `dati`: i campi dello strato (fasce, scale, testi, `nomi`, `gruppi: {nome: righe da pescare (0–50)
  | null}`, …); un campo sconosciuto → 422 con il suggerimento, un valore derivato (Vita, danno, Mana) → 422. Un pezzo
  `{nome}` senza `voce_id` crea al volo lo spunto (D6). `eredita` che fa un giro → 422. Il salvataggio passa dal
  controllo del motore: un errore del preset → 422, i suoi avvisi in `note`. Pezzi: spunto, abilità, oggetto, status (al
  più 400); ambiti: razza, tipo di possedimento, preset, organizzazione, possedimento (al più 10).
- `POST /api/preset/{id}/archivia` e `/ripristina` → `{id, …come GET}`. Un preset archiviato non si applica a chi nasce;
  nulla si cancella. 404 «Preset non trovato.».

## Istanza personale delle abilità concesse e status come fonte (D81)

Dettagli in `docs/migrazione/archivio/D81.md`.

- **`AbilitaConosciuta`, campi nuovi**:
  - `livello_concesso`: il grado a cui una fonte concede adesso quell'abilità; `null` se nessuna. C'è su ogni riga di quell'abilità.
  - `personale` (solo sulla riga del livello concesso, quella con `concessione_id`): `{id, grado, pct, usi, provvisoria, istanze}` dell'istanza personale più recente; `null` finché l'abilità non è mai stata usata, e sempre per un'attiva o una passiva.
  - `concessa_id` (solo su un'istanza del personaggio): l'id dell'istanza del livello concesso, se c'è.
  - `provvisoria`: istanza del personaggio nata al primo uso di un'abilità concessa.
  - `istanze` e `istanza_n` contano le sole istanze del personaggio; il livello concesso porta 1 e 1.
  - `grado_abilita`: il più alto fra il livello concesso e il grado delle istanze del personaggio (D62); un blocco lo può limitare (D89, più sotto).
- **Usare un'abilità concessa** (`POST /api/characters/{id}/abilita`, un'azione di scontro, `POST /api/abilita/istanze/{id}/usi`): l'uso si registra sull'istanza personale, che nasce allo 0% se manca. `uso.istanza_id` e `uso.nodi[].istanza_id` sono l'istanza personale.
- `GET /api/abilita/istanze/{id}/usi` sul livello concesso → lo storico dell'istanza personale.
- `POST /api/abilita/istanze/{id}/personale` → `Conosciute` con `id` = l'istanza personale di quell'abilità concessa. Se non c'è nasce adesso, allo 0%. Solo Master. Su un'istanza del personaggio torna lei.
- `PATCH /api/abilita/istanze/{id}` sul livello concesso → 422: il grado è quello della concessione. Si alza l'istanza personale.
- `POST /api/abilita/portatori/{tipo}/{id}` a chi ha l'abilità solo per una concessione: nasce (o viene confermata) la sua istanza personale. Per un'attiva o una passiva l'istanza che ha diventa sua. 422 «conosce già» solo se ne ha già una sua, non provvisoria.
- Un nodo del paradigma porta `concessa: bool`.
- **Status come fonte**:
  - `POST /api/status` e `PATCH /api/status/{id}` accettano `concessioni: [{id?, oggetto_id, vincolata?, parametri?}]` (tutte: diventano quelle mandate). Da D113 lo status agisce in proprio: comportamenti in `flags`, numeri in `modificatori`; `bonus` e `comportamenti` → 422 (sezione «Status e combinazioni»).
  - Una passiva concessa da uno status è un effetto permanente del personaggio: non scala con gli stack; una riga senza valore vale `parametri.valore` della concessione, altrimenti l'intensità dell'istanza dello status (D113, scelta 2512).
  - La risposta porta `concedibili` e, per ogni status, `concessioni` e `concessioni_ereditate` (quelle degli status da cui deriva, con `da_id`); `note` dopo una scrittura che cambia le concessioni.
  - `concessa_da.fonte_tipo` può essere `"status"`. Se lo status è nascosto al giocatore (D53), chi non è il Master riceve `{fonte: "un effetto nascosto", fonte_id: null, nascosta: true}`; lo stesso in `concessa_da` della spiegazione di un numero.
  - Vale per PG e PNG. Le concessioni vincolate valgono finché lo status è addosso; le non vincolate sono consegnate quando lo status arriva.

## Insight, prestito e blocco, consegne degli status (D88, D89, D90)

Dettagli in `docs/migrazione/archivio/D88_D90.md`.

- **`AbilitaConosciuta`, campi nuovi**:
  - `grado_abilita`: il grado a cui il personaggio **agisce**. Mai sotto il livello concesso, mai sopra il grado usabile di un blocco.
  - `grado_proprio`: il grado delle sole istanze del personaggio (D62); 0 se non ne ha.
  - `prestito`: una fonte la concede sopra il suo grado.
  - `blocco`: `{grado, rami, status_id, status, istanza_id, attivo}` dello status che limita l'abilità; `null` se nessuno. `attivo` = il grado usabile è sotto quello che avrebbe. Per chi non è il Master uno status nascosto dà `status: "un effetto nascosto"` e gli id `null`.
  - `progresso_rami`: su un ramo, il moltiplicatore del progresso imposto da un blocco su un'abilità da cui discende; `null` = nessun effetto.
  - `barra_nascosta`: su un'istanza del personaggio, vale un prestito o un blocco: la scheda mostra `grado_abilita` e non la barra personale. `grado` e `pct` ci sono comunque.
  - `puo_evolvere` è sempre falso sul livello concesso.
- `POST /api/abilita/istanze/{id}/avanza` `{punti}` (Master; `punti` > 0, al massimo 10.000) → `Conosciute` più:
  - `id`: l'istanza personale che è avanzata (indicando il livello concesso vale la sua istanza personale, che nasce se manca);
  - `avanzamento`: `{istanza_id, punti, moltiplicatore, grado_prima, pct_prima, grado, pct, avanzo, flusso: [{istanza_id, nata, punti, grado_prima, pct_prima, grado, pct}], agito, passi: [{grado, agito, cambio, punti, pct}], avvisi}`. `agito` = il grado a cui agiva; `moltiplicatore` = quello dei rami;
  - **oltre il 100% del grado X (D93)** i punti in più non tornano indietro: passano all'istanza che il personaggio sta riapprendendo (la più alta sotto X), o a una nata adesso. **Passano uno a uno (D101)**, senza cambio dei pesi: chi li riceve avanza come se il Master li avesse dati a lui, e dare i punti al nodo padroneggiato o all'istanza in apprendimento dà lo stesso risultato (Spada X 100%, +10 → nuova Spada al I, 10%). `flusso` dice dove: `punti` sono i punti assegnati che sono passati, `nata` = l'istanza è nata per riceverli. `avanzo` vale sempre 0; l'istanza che li riceve e arriva a X si fonde con il nodo padroneggiato (D100): resta in `flusso` con il suo id, e sulla scheda è un percorso del nodo;
  - `avvisi`: testi per il Master (ramo rallentato o fermo, dove è finito l'eccesso);
  - `richiesta_id` se l'istanza è arrivata al grado X.
  - 422 su un'attiva o una passiva, o con punti non validi.
- `PATCH /api/abilita/istanze/{id}` resta la correzione a mano, senza cambio.
- `POST /api/abilita/istanze/{id}/varianti` e `/specializzazioni` sul livello concesso → 422: nascono solo sull'istanza personale.
- **Blocco**: `POST /api/status/portatori/{tipo}/{id}` accetta `blocco: {abilita_id, grado, rami?}` (`rami` da 0 a 1, predefinito 1).
  - Lo status diventa il limite di quell'abilità: un'istanza a sé, senza regole degli stack. `stack`, `valore` e `chiave` non si usano.
  - 422 se il portatore non è un PG o un PNG, se non conosce l'abilità, se l'abilità non ha i gradi, se il grado è fuori da 1–X.
  - Ogni riga di `status` porta `blocco: {abilita_id, abilita, grado, rami}` oppure `null`.
  - Si toglie e scade come ogni status.
- **Insight**:
  - `Character.insight`: gli insight applicati del PG, dal più recente: `[{id, pg_id, npc_id, creatura_id (D386), portatore, istanza_id, abilita_id, abilita, fonte, fonte_id, fonte_tipo, grado_concesso, punti, grado_prima, pct_prima, grado_dopo, pct_dopo, stato, verso, istanza_nata, nuova_istanza_id, creato_at, modificabile, concessione_id, ticket_id}]`. `concessione_id` e `ticket_id` solo per il Master. `modificabile` = l'istanza è rimasta come l'insight l'ha lasciata.
  - `verso` (D91): `ricevuto` = la aveva a un grado non inferiore, il grado ricevuto è diventato avanzamento; `percorso` = la aveva più in basso e la concessione non è vincolata: è salito a `grado_concesso`, e il suo percorso (`punti` maturati a `grado_prima`) è diventato avanzamento.
  - `istanza_nata` (D92): la aveva solo a X, e `istanza_id` è una nuova istanza nata per ricevere l'insight.
  - Una concessione vincolata dà l'insight una volta sola per personaggio, la prima volta che vale (D95).
  - `GET /api/insight?stato=applicato|annullato|riappreso|tutti` (Master) → `{insight: [...]}`.
  - `PATCH /api/insight/{id}` `{punti}` (Master; 100 = ciò che il programma dà) → `{insight}`. L'istanza torna com'era e avanza con i punti indicati. Per `verso: "percorso"` sono punti maturati al grado di prima. 409 se con quei punti l'istanza supererebbe X, 100%.
  - `POST /api/insight/{id}/annulla` (Master) → `{insight}`. L'istanza torna com'era; per una salita, al grado di prima della consegna. Un'istanza nata per l'insight resta, al grado I e allo 0%.
  - `POST /api/characters/{id}/insight/{insight_id}/riapprendi` (il giocatore per il suo PG, o il Master) → 201 `{character, istanza_id}`. L'insight si toglie e nasce una nuova istanza al grado I. Con `istanza_nata` l'istanza è quella dell'insight, che resta dal grado I. 409 per `verso: "percorso"`: lì la scelta è `separa`.
  - `POST /api/characters/{id}/insight/{insight_id}/separa` (il giocatore per il suo PG, o il Master; D103) → 201 `{character, istanza_id}`. Solo per `verso: "percorso"`: al posto della salita il personaggio **tiene separate le istanze**. Quella che aveva torna a `grado_prima`, `pct_prima`; quella consegnata nasce come istanza distinta (`istanza_id`), a `grado_concesso` e allo 0%. Nessun insight: lo stato passa a `riappreso` e `nuova_istanza_id` è l'istanza nata. Se la scelta non viene fatta vale la salita (D91). Apre un avviso per il Master. 409 per `verso: "ricevuto"`.
  - 409 dalle ultime quattro se l'insight non è più applicato o se l'istanza è cambiata dopo.
  - Ogni insight apre un avviso (`kind: "avviso"`) per il Master.
- **Regole**: `GET /api/regole` (Master) → `{regole: [{chiave, nome, descrizione, valore, seed, min, max, si_no, scala}]}`. `PUT /api/regole/{chiave}` `{valore}` → `{regola: {…}}`, **solo la regola cambiata** (D419). Ogni cambio lascia la sua traccia: `GET /api/regole/storia?sessione=` (Master) → `{cambi: [{id, chiave, nome, prima, dopo, utente_id, utente, at, sessione, ora_gioco}]}`, dal più recente; il racconto della sessione la dà al Master (`regole`). D420: anche `crescita_<rarità>` di una rarità aggiunta al catalogo (valore di partenza 1). Chiavi: `rapporto_gradi` (da 1 a 10, seed 1,6), `crescita_<rarita>` (D345), `dadi_del_tavolo` (D369, `si_no`: solo 1 o 0, seed 1) `visione_partenza_<campo>` (D371, a scala: `scala` = i nomi dei gradi Nulla…Intero, il valore è l'indice 0–4) e `stato_grave_sotto` (D371, da 1 a 99, seed 50: la vita a parole dice «Gravemente ferito» fino a questa percentuale). Dalla revisione 0101 (D410) anche i numeri del gioco che erano nel codice: `magia_*`, `miracolo_*`, `morte_*`, `creazione_*`, `livello_*`, `creatura_*`, `taglia_*`, `scala_*`, `difficolta_*`, `bottino_tiri_max`, `critico_moltiplicatore`, `colpire_minimo`/`_massimo`, `incantesimo_danno_min`/`_max` (l'elenco con limiti e descrizioni è in `app/regole.py`, `NUMERI_DEL_GIOCO`). Una regola cambiata vale dalla richiesta dopo: anche `GET /api/rules` (`creation`, `level`, `rarities`, `rarita`) la legge. Una regola `si_no` con un altro valore, o una a scala con un valore non intero → 422. Si cambiano dall'Area Master, finestra «Regole del tavolo» (le regole `si_no` e a scala). D446 (revisione 0104): `fusione_fonti_base` (seed 2).
- **Fasce del backlash** (D449, Master): `GET /api/backlash/fasce` → `{fasce: [{chiave, status_id, status, soglia, soglia_regola, effetto {lancio, danno, a_terra}, scritto}]}` nell'ordine della scala; `soglia` null per l'ultima (catastrofico). `PUT /api/backlash/fasce` `{fasce: [{chiave, soglia?, effetto? {lancio?, danno?, a_terra?}}]}`: tutto o niente; 422 con il motivo (lancio fuori da 0–1, danno negativo, a terra non sì/no, soglie che scendono lungo la scala, soglia sull'ultima fascia, fascia sconosciuta o senza status). Le soglie lasciano la traccia (D419). Risponde come la lettura.
- **Concessioni** (titoli, talenti, classi, razze, status): ogni riga accetta e ritorna `limite_consegne` (da 1 a 999; assente o `null` = senza limite) e ritorna `avviso` (testo, o `null`).

## Fusione dei nodi padroneggiati e più genitori (D99, D100)
Riassunto in `docs/migrazione/archivio/D99_D100.md`. Revisione `0027`.

**Un solo nodo padroneggiato (D100).** Per la stessa abilità un personaggio ha al massimo un nodo padroneggiato e le
istanze in apprendimento. Un'istanza che arriva a X si fonde con il nodo: nell'elenco è una voce sola.
- `AbilitaConosciuta`, campi nuovi:
  - `grado_nodo`: la somma dei gradi dei percorsi del nodo (X + X = 20). Per ogni altra voce è `grado`. `grado` resta
    quello della riga, da 1 a `x`;
  - `percorsi: [{id, n, grado, pct, cicli_chiusi, usi, acquisita_at, ciclo_chiuso, rami}]`: le righe che compongono
    la voce, lei per prima. Una sola per chi non è fuso. I percorsi fusi non compaiono come voci;
  - `chiudi_id`: l'id del percorso a X che deve ancora chiudere il suo ciclo (lì va
    `POST /api/abilita/istanze/{id}/specializzazioni`); vuoto se nessuno;
  - `evolve_id`: l'id del percorso che ha un ramo da aprire (è l'`istanza_id` della richiesta di evoluzione); vuoto se
    nessuno;
  - `nato_da_id`: su un ramo, il percorso della madre da cui è nato. `parent_id` è il nodo di quel percorso;
  - `genitori_ids`: i genitori della definizione, il primo per primo (D99).
- Campi che cambiano significato: `istanze` e `istanza_n` contano il nodo e le istanze in apprendimento; `usi` è la
  somma dei percorsi; `ciclo_chiuso` è vero quando ogni percorso ha chiuso il suo ciclo; `puo_evolvere` quando almeno
  un percorso ha un ramo da aprire; `grado_abilita` è il grado del nodo padroneggiato, altrimenti l'istanza più alta;
  `complessivo` conta ogni abilità che discende dalla radice una volta sola.
- `Particolarita`, campi nuovi: `percorso_id`, `percorso_n` (da quale percorso del nodo nasce), `ciclo_nodo` (quale
  ciclo del nodo ha chiuso). ~~Ogni riga di `modificatori` porta `sotto_il_nodo`.~~ Tolto da D112.
- Le rotte che ricevono l'id di un'istanza accettano anche l'id di un percorso fuso:
  - `PATCH /api/abilita/istanze/{id}` corregge quella riga. Portarla a X la fonde; riportarla sotto X la rimette in
    apprendimento. Il grado resta da 1 a `x` (422 oltre);
  - `DELETE /api/abilita/istanze/{id}`: sul nodo toglie tutti i suoi percorsi; su un percorso toglie lui e i rami nati
    da lui. 409 senza `rami=true` se ci sono rami;
  - `GET /api/abilita/istanze/{id}/usi`: sul nodo lo storico di tutti i percorsi; su un percorso il suo;
  - usare un percorso (`POST /api/characters/{id}/abilita`, anteprima, uso a mano) usa il nodo.
- `POST /api/abilita/istanze/{id}/avanza`, `PATCH`, un insight: se l'istanza arriva a X la risposta porta già il nodo
  fuso.

**Una passiva vale solo sotto il suo nodo (D100).** *Rivisto da D112: una passiva vale secondo la sua condizione
d'uso, non secondo il nodo da cui viene. `esclusi` non c'è più; il motivo di una riga che tace è «vale solo usando «…»
o un suo discendente». Vedi la sezione «D112».*
- `Paradigma` (da `USO.paradigma`, nelle azioni): `attivi` = gli id delle definizioni in uso con i loro antenati.
- Sulla scheda (`Character.derived[].modificatori`, `stats[].modificatori`): il bonus di una specializzazione a
  `precisione`, `critico`, `moltFis`, `moltMag` sta fra gli `scartati`, con `motivo` = «vale solo usando «…» o un suo
  ramo». `value` è il valore di base.
- Nell'anteprima e nell'azione (`/api/characters/{id}/abilita`, `/api/scontri/{id}/azione`, `anteprima`, `reazione`)
  quei bonus valgono se il loro nodo è in uso: `richieste[].soglia` e i danni li comprendono.

**Più genitori (D99).** Solo schema.
- `Abilita`, campi nuovi: `genitori_ids` (il primo è `deriva_da_id`). `deriva_catena` contiene tutti gli antenati,
  ognuno una volta; `rami` conta i figli per ogni genitore.
- Nessuna rotta scrive i genitori in più.

## Status e combinazioni (`/api/status`, solo master)
Gli status sono voci del catalogo (D4): ognuno ha un id e può derivare da un altro (`parent_id`: ne eredita i flag,
ciò che concede e i campi lasciati vuoti; per il motore è anche il suo genitore). **Da D113 lo status agisce in
proprio**: i suoi comportamenti sono fra i suoi `flags`, i suoi numeri sono le sue righe di `modificatori` (effetto in
corso); un derivato eredita gli uni e le altre. Può anche concedere abilità (`concessioni`, D81). Uno status nasce solo
qui, dall'editor del catalogo: gli altri editor lo scelgono dall'elenco.
- `GET /api/status` → `{id?, note?, status: [{id, nome, descrizione, parent_id, genitori_ids, polarita, unibile, priorita,
  eccezione_priorita, durata_suggerita_s, stack_max, soglia, diventa_id, dispellabile, tipo_danno, flags, alias, propri,
  archiviata, alla_scadenza, modificatori, modificatori_ereditati, concessioni, concessioni_ereditate}],
  concedibili, turno_secondi, combinazioni: [{id, a, b, risultato, a_nome, b_nome, risultato_nome}], flags: [{key, testo,
  modificatore}], tipi_danno: [{rif, nome, origine, archiviata}], basi: {flag: id}, priorita_regola: 1}`.
  - `flags` = tutto ciò che il motore legge, propri ed ereditati (l'editor ricava i propri togliendo quelli dei
    genitori). In testa, `flags[].modificatore` vero = è un comportamento (ciò che lo status fa a chi lo porta), falso =
    quando finisce e le altre regole.
  - `modificatori` = le righe proprie (con `effetto: "in_corso"`); `modificatori_ereditati` = quelle degli antenati,
    dal più lontano, con `da_id`.
  - `propri = {durata_suggerita_s, stack_max, soglia, diventa_id, alla_scadenza, unibile, priorita, eccezione_priorita,
    tipo_danno}` = ciò che lo status dice di suo, senza eredità (`null` = ereditato o non definito). Fuori da `propri`
    gli stessi campi valgono con l'eredità.
  - `genitori_ids` (D122) = i genitori diretti, il primo è `parent_id`. Un campo vuoto si eredita dal più vicino (a pari
    distanza, dal primo genitore); flag, righe e concessioni da tutti gli antenati, una volta sola.
  - **Regola di ramo (D122)**: `unibile` (vero, falso, `null`) vale falso se anche un genitore lo dice; un capostipite
    che non dichiara vale falso. `priorita` = la più alta (numero più basso) fra i genitori; un capostipite che non la
    dichiara ha `priorita_regola` (1). `eccezione_priorita` = l'eccezione «si unisce comunque», ereditata come gli altri
    campi; `null` = nessuna.
  - `alla_scadenza` (D113 §6, D131) = `{status_id, nome, durata_s, perenne, finche_origine, stack, valore, probabilita} |
    null`: un'applicazione di status completa, la forma di ogni veicolo (D4, `app/applicazione.py`). Quando un'istanza
    scade per durata, chi la portava riceve quello status così, con l'origine dello status scaduto. Durata: `durata_s`
    in secondi, `perenne`, `finche_origine` (al più uno; nessuno = la durata suggerita dello status che arriva, e se
    non ne ha, perenne). Si eredita **intera** dall'antenato più vicino che ne ha una.
  - `tipo_danno` è un riferimento (D41): `fisico`, `magico`, `puro`, oppure `voce:<id>` (una sfera, un dominio divino,
    uno status; Veleno indica se stesso). `basi` dice quale status il motore applica da solo per un flag (scudo,
    salvavita…). `categoria`, `categorie`, `forma`, `comportamenti` e `flags_propri` non ci sono più.
- `POST /api/status` `{nome, descrizione?, polarita?, parent_id?, genitori_ids?, unibile?, priorita?, eccezione_priorita?,
  flags?, stack_max?, soglia?, diventa_id?, durata_suggerita_s?, dispellabile?, tipo_danno?, danno_proprio?, alias?,
  modificatori?, concessioni?, alla_scadenza?}` → 201, stessa risposta di `GET` con `id` e `note`.
  - Con `parent_id` è un derivato: polarità e «dissolvibile» non indicati sono quelli del genitore. `genitori_ids` = i
    genitori in più (al più 10), solo con `parent_id`.
  - `flags` = i flag propri, comportamenti compresi (ogni chiave di `flags` in testa). `modificatori` = le righe dello
    status, tutte (§ Modificatori; una riga senza valore vale l'intensità dell'istanza). `concessioni` come per le altre
    fonti.
  - `priorita`, `eccezione_priorita`: interi da −1000 a 1000, o `null`.
  - `alla_scadenza: {status_id, durata_s?, perenne?, finche_origine?, stack?, valore?, probabilita?} | null` (D131;
    `null` = niente, o quello del genitore). Vuoti: durata suggerita, uno stack, intensità 0, probabilità 100. Si
    controlla che lo status esista (anche archiviato, anche **lo status stesso**: una catena che gira la ferma il motore
    dopo 100 passaggi), una durata sola, `durata_s` intero da 1 a 31.622.400, `stack` da 1 a 99, `valore` entro
    ±1e9, `probabilita` maggiore di 0 e al più 100. `secondi` (la forma della `0039`) non c'è più: 422.
  - `tipo_danno` = il `rif` di un tipo che esiste (un nome al posto del riferimento è 422, anche se il tipo esiste);
    `danno_proprio: true` = lo status è lui stesso un tipo di danno.
  - **Campi tolti, 422 per tutti** (D118), anche `null` o vuoti: `comportamenti` e `bonus` («Lo status agisce in
    proprio (D113): scrivi il comportamento in `flags` e il numero in `modificatori`…»); `categoria` (D122: «…fai
    derivare gli status che si escludono da uno stesso status che dichiara `unibile` = false»).
- `PATCH /api/status/{id}` con gli stessi campi: cambiano solo quelli presenti; `null` torna a ereditare (`nome`,
  `polarita`, `dispellabile`, `danno_proprio` non possono essere `null`: 422). Vale subito per chi lo ha addosso e per i
  derivati. Rinominando, il nome di prima resta fra gli altri nomi. `concessioni` (tutte): chi ha addosso lo status
  riceve subito le nuove e perde le vincolate tolte; `note` dice ciò che è successo.
- `POST /api/status/{id}/archivia`, `POST /api/status/{id}/ripristina`: uno status archiviato non si propone più; chi
  lo ha addosso lo conserva e le meccaniche che lo indicano continuano a funzionare.
- 422: nome già usato (altri nomi compresi), polarità mancante su uno status di base, flag sconosciuto, genitore che
  chiude un giro (anche fra i genitori in più), un genitore in più senza `parent_id` o uguale al primo, «diventa» senza
  soglia o verso se stesso, tipo di danno sconosciuto, un tipo di danno con il nome di un altro, togliere «danno
  proprio» a uno status di cui un altro infligge il danno, «alla scadenza» verso uno status che non c'è o con
  un'applicazione non valida, righe di modificatori o concessioni non valide. 404 se non esiste.
- `POST /api/status/combinazioni` `{status_a, status_b, risultato?}` → 201, stessa risposta di `GET`. Ogni campo è l'id di uno
  status oppure il suo nome. L'ordine dei primi due non conta (si salva con `a < b`); vale anche per i derivati dei due.
  **`risultato` vuoto (D122)**: accettata, i due status si tolgono e non nasce nulla. 422 se uno non è nel catalogo, se i
  due sono lo stesso status, se la regola esiste già (anche con il risultato vuoto).
- **La regola di ramo al tavolo (D122)**: ogni status applicato (in scontro, dal Master, per soglia, per combinazione,
  «alla scadenza», da una concessione o da un blocco) passa da lì. Due status dello stesso ramo convivono solo se il
  ramo è `unibile` o se una delle due istanze ha un'eccezione con priorità più alta della regola; altrimenti resta il
  derivato, poi la priorità più alta, poi il nuovo. Se il nuovo perde contro anche uno solo, non si applica e nulla si
  toglie (lo dice il registro). Uno status posseduto come tratto non si toglie: è il nuovo a non applicarsi. Lo stesso
  status riapplicato non passa dalla regola.
- `DELETE /api/status/combinazioni/{id}` → stessa risposta di `GET`; 404 se non esiste. Le richieste già aperte restano.
- **Richiesta `combinazione_status`** (D12): quando a qualcuno si applica uno status che, con uno che ha già addosso,
  corrisponde a una o più regole, lo status si applica comunque, nel registro compare «combinazione possibile…
  (richiesta al Master)» e si apre **una** richiesta di decisione (`autore_tipo: "sistema"`). Succede in uno scontro e,
  dal passo 6b, anche fuori, quando il Master dà uno status (vedi sotto). Contenuto (versione 2):
  `contenuto = {pg_id, npc_id, creatura_id, scontro_id, combattente_id, in_arrivo_id, alternative: [{regola_id,
  presente_id, risultato_id}], presente_id, risultato_id, regola_id?, durata_s, valore}` (`risultato_id` può essere
  `null`, D122: i due si annullano; in quel caso la scelta la dice `regola_id`). Il portatore è uno solo fra `pg_id`,
  `npc_id` e `creatura_id` (l'esemplare); `scontro_id` e `combattente_id` dicono in quale scontro è nata (`null` fuori
  dagli scontri) e sono l'unico riferimento per un'evocazione. `presente_id` e `risultato_id` sono la combinazione
  scelta: già compilati se l'alternativa è una sola, `null` se sono più di una. Una richiesta identica ancora aperta non
  si ripete. Non nasce in anteprima.
  - `POST /api/tickets/{id}/decisione` `{esito: "accettata"}` toglie i due status e applica il risultato per `durata_s`
    secondi (se `null`: la durata suggerita del risultato, altrimenti un turno = 6; 0 = finché non viene rimosso) con
    intensità `valore`. Se il portatore è in uno scontro in corso lo fa lo scontro (lo stato di prima va nella cronologia,
    «Annulla») ed `esito.risultato = {pg_id | creatura_id, scontro_id, combattente_id, applicato_id, durata_s}`; altrimenti
    si fa direttamente sul portatore ed `esito.risultato = {pg_id | npc_id | creatura_id, applicato_id, durata_s}`.
  - Con il risultato vuoto i due status si tolgono e non si applica nulla.
  - Con più alternative serve `accettata_modificata` con `presente_id` e `risultato_id` indicati (oppure `regola_id`); allo stesso modo il
    Master può cambiare risultato, `durata_s` e `valore`.
  - 422, e la richiesta resta aperta, se il portatore non ha più addosso i due status, se è inerme in uno scontro, se
    non esiste più, se è un'evocazione o la creatura di uno scontro chiuso, o se il risultato non è nel catalogo. Per un
    PG la richiesta si può accettare anche dopo la chiusura dello scontro. `rifiutata` non cambia nulla.

### Status addosso ai portatori (passo 6b; D4, D15)
`GET /api/status` (Master): vedi sopra; ogni definizione ha `durata_suggerita_s` (D47) e `flags` (propri ed ereditati).

**`Character.status`** (e `status` nelle risposte qui sotto): `[{id, status_id, nome, descrizione, polarita, durata_s,
turni, stack, valore, chiave, statistica_id, tipo_danno, origine_voce_id, applicata_at, visibile, flags, veicolo,
origine_pg_abilita_id, origine_abilita, usata_da_pg_id, usata_da, blocco, aggiunte, eccezione, tratto?}]`. `visibile: false` = il
giocatore non lo vede (D53): **una scheda letta da chi non è il Master non contiene gli status nascosti**, in nessuna
rotta; il Master li riceve tutti. `flags` = i comportamenti dello status, propri ed ereditati (uno scudo si riconosce da
`scudo`). `aggiunte` (D120) = `[{status_id, nome, valore, flags}]`: ciò che l'istanza porta in più, scritto alla nascita
da una passiva di chi l'ha applicata; `eccezione` (D122) = la priorità «si unisce comunque» data all'istanza da una
passiva, o `null`.
**Origine (D55):** `veicolo` = come è arrivato: `mano` (dato dal Master con le rotte qui sotto), `abilita` (da
un'abilità usata: `origine_abilita` ne è il nome, `usata_da_pg_id` e `usata_da` il PG che l'ha usata, vuoti per un
PNG o una creatura), `sistema` (dal programma: morte, combinazione accettata), `null` = non registrato (nato prima
del passo 6c-3). `origine_voce_id` vuoto non vuol dire «dal Master».

**Solo il Master (D55).** Tutte le rotte di `/api/status` rispondono 403 «Operazione riservata al Master.» a un
giocatore, per qualsiasi portatore, anche il proprio PG. Un giocatore agisce sugli status solo usando le abilità del
suo PG («Usa abilità» dalla scheda e l'azione di scontro).

Il Master dà, toglie e modifica uno status su qualsiasi portatore, in qualunque momento, dentro o fuori da uno scontro.
`tipo` = `pg` | `npc` | `creatura` (l'id è quello del PG, del PNG o dell'esemplare di creatura). Sono le sole tre
operazioni che scrivono gli status (applica, rimuovi, modifica). Se il portatore è in uno scontro in corso, lo scontro
vede il cambiamento alla sua prossima azione.
- `GET /api/status/portatori/{tipo}/{id}` → `{portatore: {pg_id | npc_id | creatura_id, nome}, status: [...],
  turno_secondi: 6}`, con gli status nella forma di `Character.status`. 404 se il portatore non esiste.
- `GET /api/status/portatori/{tipo}/{id}/maledizioni` → `{maledizioni: Maledizione[]}` (D362): le sole maledizioni,
  nella forma di `Character.maledizioni` (con `effetti` e `concede`), anche le nascoste. La tab «Maledizioni» del PNG.
- `POST /api/status/portatori/{tipo}/{id}` `{status, durata_s?, perenne?, stack?, valore?, chiave?, visibile?}`
  (`visibile: false` = il giocatore non lo vede; lo status agisce comunque. Se si somma a uno che il portatore ha già,
  resta com'era quello; uno status nascosto che arriva alla soglia o si combina dà un risultato nascosto. `chiave` = per una
  resistenza, una vulnerabilità o un danno a turno il tipo di danno, per nome o per riferimento: si salva come collegamento
  alla sua voce; per «Modifica» la statistica di combattimento) → 201, la risposta di
  `GET` più `registro` (cosa è successo, riga per riga) e `richieste` (id delle richieste di combinazione aperte).
  `status` = id o nome di uno status del catalogo (un nome che non c'è → 422: niente status liberi). Durata: `durata_s`
  in secondi (1–31.622.400) oppure `perenne: true`; senza nessuno dei due vale la durata suggerita dello status e, se
  non ne ha, resta finché non viene rimosso. `stack` 1–99, `valore` = intensità, `chiave` = a cosa si riferisce (il tipo
  di danno di una resistenza, la statistica di una modifica).
  Valgono le regole di uno scontro: se lo ha già, gli stack si sommano (fino al massimo dello status) e resta la durata
  più lunga; gli scudi si sommano; alla soglia lo status diventa quello successivo (3 Gelo → Congelato per 6 secondi);
  chi è rivelato non diventa invisibile (lo dice `registro`, e non si applica nulla); vale la regola di ramo (D122): chi
  perde si toglie, o il nuovo non si applica. Con `blocco` vale la stessa regola: se il nuovo perde → 422. Su un PG ogni riga di `registro`
  va anche nel registro del combattimento, tranne quelle che nominano uno status nascosto (il registro lo legge anche il
  giocatore).
- `PATCH /api/status/istanze/{id}` `{durata_s?, perenne?, stack?, valore?, visibile?}` → la risposta di `GET`. Cambia solo i
  campi indicati: `durata_s` allunga o accorcia, `perenne: true` toglie la scadenza, `visibile` mostra o nasconde lo status
  al giocatore. 422 senza nessun campo o con valori fuori intervallo, 404 se l'istanza non esiste.
- `DELETE /api/status/istanze/{id}` → la risposta di `GET`; 404 se non esiste.

### Specializzazioni e passive generali (D105, D106): superato da D112

Tutto ciò che questa sezione descriveva non c'è più: i 422 per i modificatori «non ammessi» su una specializzazione e
per l'effetto «sempre»; la chiave `specializzazione` di `GET /api/catalogo/modificatori`; i campi `non_ammesso`,
`sotto_il_nodo`, `fuori_dalle_azioni`; `specializzazioni` sugli status di uno scontro. Resta vero: bombe e trappole in
`in_attesa` portano `uso`, come le finestre di reazione, e `uso.valori` non esce mai verso un client. Com'è adesso è
qui sotto.

## D112: ogni variazione è un'abilità concessa da una fonte

Revisioni `0032`–`0034`. Nessuna rotta nuova: cambia ciò che alcune accettano e ciò che rispondono. Dettagli nei file
`docs/migrazione/archivio/D112_A.md` … `D112_E.md`.

**La condizione d'uso di un'abilità passiva** (`/api/abilita`)
- `vale_usando_id` in `POST` e `PATCH`; `vale_usando_id` e `vale_usando: {id, nome} | null` in lettura. Vuoto = vale
  sempre. Con un valore: vale solo durante un'azione compiuta con quell'abilità o con un suo discendente.
- 422: su un'abilità che non è passiva; verso sé stessa; verso un'abilità che non c'è; verso un'altra passiva.
- Sulla scheda una riga di modificatore di una passiva con condizione d'uso sta fra gli `scartati` della spiegazione,
  con `condizione` e `motivo`. Nell'anteprima e nell'azione vale se l'abilità indicata è fra quelle in uso.

**I due bersagli nuovi dei modificatori**
- `{bersaglio_tipo: "costo", risorsa_id?, tipo, valore}`: il costo dell'azione in corso. Senza `risorsa_id` vale per
  ogni costo. Il risultato non scende mai sotto zero.
- `{bersaglio_tipo: "intensita_status", status_id, tipo, valore}`: l'intensità di quello status (o di un suo
  derivato) quando un'azione di chi possiede l'abilità lo applica. Il numero resta scritto sull'istanza.
- Su quali azioni valgono lo dice la condizione d'uso della passiva che li porta.
- `GET /api/catalogo/modificatori`: i due bersagli in `bersagli`; `status` (gli status fra cui scegliere);
  `in_azione` (ciò che un'azione legge, per l'avviso dell'editor).
- Nello stato di uno scontro (`public`) un costo cambiato porta `valore` (quello che vale) e `valore_base` (quello
  scritto).

**La specializzazione concede un'abilità** (`/api/abilita`, solo Master)
- `POST /istanze/{id}/specializzazioni` `{abilita_id}` oppure `{nuova: <corpo di POST /api/abilita>}`, più
  `contesto_dio`. Risposta: `Conosciute` più `abilita_id`.
- `PATCH /particolarita/{id}`: solo per una variante; su una specializzazione → 422.
- `DELETE /particolarita/{id}`: toglie la specializzazione e l'istanza dell'abilità che lei teneva in vita.
- Si concede un'abilità passiva o attiva del catalogo, non archiviata. È il solo controllo.
- Due fonti che concedono la stessa abilità: nessun rifiuto, una sola istanza. La specializzazione dice
  `tiene_istanza: false` se l'istanza è tenuta da un'altra fonte.
- I campi di ogni abilità del personaggio e di ogni specializzazione sono in «Abilità dei personaggi».

**Lo status concede le sue abilità** (`/api/status`): *superato da D113* (revisione `0036`). Lo status agisce in
proprio: `comportamenti` e `bonus` → 422, i comportamenti stanno in `flags` e i numeri in `modificatori`, che si
scrivono e si leggono come righe dello status (sezione «Status e combinazioni»). Resta vero:
- `parametri.valore` è accettato sulla concessione di un'abilità, da ogni fonte (titoli, talenti, classi, razze,
  status): è l'intensità per le righe senza valore.
- Un'abilità avuta per uno status nascosto (D53) ora compare nella scheda del giocatore, con la fonte «un effetto
  nascosto» (D113, scelta 2513).

**Nello scontro**
- L'azione porta `uso.attivi` (gli id delle definizioni in uso con i loro antenati). `uso.esclusi` non c'è più; in
  uno scontro salvato prima si ignora, come le voci `spec:` fra le abilità e `specializzazioni` su uno status.
- Ogni abilità di un combattente porta `vale_usando: {abilita_id, nome} | null`.
- Una passiva senza condizione d'uso vale sempre, attacco base compreso. Una con condizione d'uso vale nelle azioni
  compiute con quell'abilità o un suo discendente e in ciò che quelle azioni creano (effetto mantenuto,
  canalizzazione, bomba, trappola).
- Gli effetti «al lancio» di una passiva che vale si aggiungono all'azione, sugli stessi bersagli.

## D113, D120–D122: lo status agisce in proprio, statistiche di una fonte, effetti aggiunti, regola di ramo

Revisioni `0036`–`0042`. Nessuna rotta nuova: cambiano corpi e risposte. Dettagli in `docs/migrazione/archivio/D113_A.md` …
`D113_D.md` e `D120_D122.md`; le voci sono già nelle sezioni di ogni rotta (status, modificatori, abilità, fonti).

**Le statistiche che una fonte dà (D113 §3)** — titoli, talenti, classi, razze (non gli status: agiscono con i loro
`modificatori`).
- `statistiche: [{statistica_id, valore, vincolata?}]` in `POST` e `PATCH` sostituisce l'elenco intero (assente = non si
  tocca; `[]` = svuota). `vincolata` predefinito falso. 422: statistica che non c'è o non indicata per id, valore 0 o
  non finito, la stessa statistica due volte, più di 50 righe.
- In lettura `statistiche: StatisticaFonte[]` nella definizione e nei possessi della scheda (titoli, talenti, razza;
  classi con `ereditata`/`vale`); `statistiche_catalogo: [{id, codice, nome, archiviata}]` nelle risposte dei cataloghi.
- Una riga vincolata vale finché il portatore ha la fonte (per una classe: l'attuale e le sue madri, come le
  concessioni, D80). Una non vincolata è un **dono**: consegnato a ogni acquisizione della fonte (anche dopo, a chi la
  ha già, se la riga nasce o smette di essere vincolata), e resta. Toglierla o cambiarla non tocca i doni già fatti.
  Vale per PG e PNG.
- Forgia: titoli e razze salvati dalla Forgia mettono i bonus `{codice: valore}` in `statistiche`, vincolati; un codice
  che non è nel catalogo, un valore 0 o non numerico non diventa nulla (lo dice la nota).

**Il contributo di una statistica (D113 §5)**: bersaglio `contributo` (§ Modificatori); `Character.derived[].contributi`
(§ Tipi). «Re dei Giochi» (seed e revisione `0039`): il titolo dà Fortuna +10 vincolata; la passiva porta `contributo`
Fortuna `fattore imposta 2`. Lo status «All In» porta `divisore imposta 1` e `fattore imposta 1`, e alla scadenza
applica «Sfortuna» per 86.400 secondi (`fattore imposta −1`, non dissolvibile).

**Passive** (§ Catalogo delle abilità): `dati` (D121), `aggiunte` (D120), `eccezioni` (D122). Valgono anche per
l'abilità da creare di una richiesta di specializzazione («crea e concedi»: `nuova` come il corpo di
`POST /api/abilita`, controllata subito). Uno scudo o un salvavita di una passiva consumati sono un uso: la passiva si
ricarica come dice la sua meccanica; senza ricarica torna intera subito (§13.1). Un comportamento senza il suo dato non
agisce.

## Devozione (`/api/devozione`, D137; solo master)

Revisione `0046`. Dettagli e scelte in `docs/migrazione/archivio/D137.md`. Il dio è una fonte, come una classe: ciò
che dà si scrive con `PATCH /api/catalogo/dei/{id}` (§ Editor del catalogo, Magia). Un PG o un PNG può essere devoto
di più dei, di ognuno una volta.

- `POST /api/devozione/pg/{char_id}` `{dio_id}` → 201 `{character: Character, note: string[]}`. Le concessioni non
  vincolate del dio (e le sue statistiche non vincolate) vengono consegnate e restano; le vincolate valgono finché è
  devoto. 422: dio archiviato, già devoto; 404: PG o dio che non esiste; 403 per un giocatore.
- `DELETE /api/devozione/pg/{char_id}/{dio_id}` → `{character, note}`. Smette di valere ciò che il dio concede in modo
  vincolato; ciò che ha consegnato resta. 422: non è devoto.
- `POST /api/devozione/png/{npc_id}` `{dio_id}` → 201 `{npc: Npc, note}`; `DELETE /api/devozione/png/{npc_id}/{dio_id}`
  → `{npc, note}`.
- `Character.devozioni` e `Npc.devozioni` = `[{id, dio_id, nome, epiteto, dominio, archiviato, acquisito_at,
  statistiche: StatisticaFonte[], concessioni: Concessione[]}]`, dal primo, letti adesso dal catalogo.
- Concessioni come per i titoli; `concessa_da.fonte_tipo` e `tratto.fonte_tipo` valgono `"dio"`. Un'istanza vincolata
  da un dio non si toglie a mano: `DELETE /api/abilita/istanze/{id}` → 409 con il nome del dio (D136).

## D124–D126: durata «finché l'origine lo mantiene», il gruppo, «insieme»

Revisione `0043`. Dettagli e scelte in `docs/migrazione/archivio/D124_D126.md`.

**La durata «finché l'origine lo mantiene» (D124).**
- Meccanica: `azione.finche_origine: true` su un effetto `status_applica` (`turni` non conta). L'origine è chi applica,
  con quell'abilità.
- `POST /api/status/portatori/{tipo}/{id}`: `origine: {tipo: "pg"|"npc"|"creatura", id}` = applicato con questa durata,
  mantenuto da quel portatore (anche lo stesso che lo riceve). 422 se si indicano anche `durata_s`, `perenne` o
  `blocco`, o se l'origine non è insieme al portatore (D126). 404 se l'origine non esiste.
- `PATCH /api/status/istanze/{id}`: `finche_origine: true` rimette questa durata (422 se l'istanza non ricorda chi l'ha
  causata, o se si indica anche una durata); `durata_s` o `perenne` la tolgono.
- Catalogo degli status: `durata_suggerita_origine` (bool o null = ereditato) in `POST`/`PATCH /api/status`, nelle
  definizioni (valore effettivo) e in `propri`.
- In lettura, ogni istanza (`SI.di`, `Character.status`, `/api/status/portatori/…`) porta `finche_origine` (bool) e
  `origine` = {tipo, id, nome} di chi l'ha causata (null se non lo ricorda). Nello stato di uno scontro l'istanza porta
  `finche_origine` = {cb (il combattente), chi (il portatore, `{pg_id: 3}`), chiave (l'abilità nello scontro)}.
- Si toglie da sola (con `rimuovi`) quando l'origine muore, perde l'abilità, smette di mantenerla o non è più insieme
  al portatore. Il tempo che passa non la fa scadere.

**Smettere di mantenere.**
- `POST /api/scontri/{id}/mantenuti/smetti` `{version, attore, abilita}` (chi controlla il combattente, o il Master):
  gli status che `attore` mantiene con l'abilità `abilita` (la chiave nello stato) si tolgono da tutti. 422 se non ne
  mantiene nessuno, e 422 se `abilita` è un'abilità passiva: ciò che applica una passiva (un'aura) non si smette
  (D190). Anche `POST /api/scontri/{id}/mantenuto/stop` (un'abilità mantenuta) toglie gli status che quella
  abilità manteneva.
- `POST /api/gruppi/mantenuti/smetti` `{tipo, id, abilita_id?}` (il Master, o il giocatore per il proprio PG; 404
  altrimenti), fuori dagli scontri: gli status che quel portatore mantiene (solo quelli nati da `abilita_id`, se
  indicata) si tolgono da tutti. Ritorna `{tolti: [{id, nome, portatore}]}` (al giocatore senza i nomi). D190: ciò
  che applica un'abilità passiva resta (422 se `abilita_id` è una passiva).
- **Insieme e portata (D192).** Se uno dei due è in uno scontro e l'altro no, non sono insieme: uno status «finché
  l'origine lo mantiene» si toglie. Resta se chi lo porta ha la **portata** per l'abilità che lo mantiene: il
  comportamento `portata` di un'abilità passiva, con il dato `{"portata": [{"abilita_id": id}]}` (in
  `POST/PATCH /api/abilita`, come ogni dato di D121).

**Il gruppo (D125)** — `/api/gruppi`, solo Master (tranne `mantenuti/smetti`).
- `GET /api/gruppi` → `{gruppi: [{id, nome, creato_at, membri: [{tipo, id, nome}]}], portatori: {pg, npc, creatura}}`
  (i portatori fra cui scegliere: tutti i PG e i PNG, gli esemplari di creature vivi, al più 100).
- `POST /api/gruppi` `{nome, membri: [{tipo, id}]}` (201), `PATCH /api/gruppi/{id}` `{nome?, membri?}` (`membri` è
  l'elenco intero): rispondono come `GET`, più `id` e `spostati: [{nome, da}]` (chi era in un altro gruppo ed è passato
  a questo: un portatore sta in un gruppo solo). 404 per un membro che non esiste, 422 per un nome vuoto o più lungo di
  80 caratteri. **D480**: anche `tempo: [{pg: {id, nome}, presente, presente_gruppo, testo}]`: un PG che entra
  indietro rispetto al presente comune dei membri di prima lo raggiunge (vive il tempo che manca riposando,
  l'orologio resta); uno avanti resta dov'è e l'avviso lo dice al Master.
- **D359** `POST /api/gruppi/{id}/sciogli` → come `GET`: sciogliere un gruppo lo **archivia** (non c'è più
  `DELETE`). Esce da `GET /api/gruppi` (e un suo id dà 404), ma resta un'organizzazione archiviata con i membri di
  allora (`GET /api/organizzazioni/{id}`), le sue missioni e la sua storia. I membri non sono più «insieme» e possono
  entrare in un altro gruppo dello stesso tipo esclusivo. Nessuno entra in un'organizzazione archiviata (409). Si
  riporta fra gli attivi con `PATCH /api/organizzazioni/{id}` `{archiviata: false}` (409 se nel frattempo un membro di
  allora è entrato in un altro gruppo dello stesso tipo esclusivo).
- `POST /api/gruppi/{id}/allinea` → come `GET`, più `arrivati: [{portatore, nome}]`: le passive «sempre» dei membri
  riapplicano sui compagni i loro status «finché l'origine lo mantiene». Lo stesso avviene da sé quando qualcuno entra
  nel gruppo.
- Chi esce dal gruppo smette di mantenere gli status che vi aveva portato e perde quelli mantenuti dagli altri.
- `GET /api/tempo/contesti` porta `proposti` (gli id dei PG del primo gruppo che ne ha); `POST /api/forge/party/rest`
  senza `char_ids` fa riposare quei PG (tutti, se nessun gruppo ha PG).

**«Insieme» e l'uscita da uno scontro (D126).**
- `POST /api/scontri/{id}/combattenti/{cid}/esce` `{version}` (solo Master): il combattente esce dallo scontro (fuga o
  uscita). Resta nello stato con `uscito: true`, fuori da `ordine` (se era il suo turno, il turno passa prima al
  successivo); gli status che manteneva sugli altri si tolgono, e perde quelli che gli altri combattenti mantenevano su
  di lui. 422 se è già uscito.
- `POST /api/scontri/{id}/chiudi`: degli status «finché l'origine lo mantiene» restano quelli la cui origine è lo
  stesso portatore o è nel suo gruppo; gli altri si tolgono. Gli status in secondi o perenni non si toccano.
- `POST /api/scontri/{id}/aggiungi`: chi entra riceve anche ciò che le passive «sempre» di chi è già nello scontro
  applicano (D125).
- `POST /api/scontri/{id}/combattenti/{cid}` con `hp: 0`: chi cade smette di mantenere. `vivo: false` → 422 (D559).

## Il gesto unico (`/api/gesto`, D224) e le rettifiche (`/api/rettifiche`, D225)

*Chi* usa *quale abilità* su *uno o più bersagli*, **stimato o applicato**. Chi agisce e i bersagli sono voci di
un'unica lista di entità. Il Simulatore e «Usa abilità» sono questa operazione.
- `GET /api/gesto/entita` → `{chi: [Entita], bersagli: [Entita], rarita: [str], taglie: [str]}` con
  `Entita = {tipo: "pg"|"npc"|"creatura", id, nome, livello, sotto, hp, hp_max}`. Il Master: `chi` = PG, PNG ed
  esemplari al tavolo (D235: vivi, di un incontro in corso o nello scontro in corso; mai di un incontro chiuso);
  `bersagli` = tutti. Un esemplare che non è al tavolo non si sceglie nel gesto né nella rettifica (404). Un giocatore: `chi` = i suoi PG;
  `bersagli` = PG ed esemplari (non i PNG).
- `GET /api/gesto/abilita?tipo=&id=` → `{abilita: [...]}`: le abilità non passive dell'entità, come le dà il motore
  (`id` = la chiave per il gesto, `istanza_id`, costi, `paradigma`, `usi_per_ricarica`, `usi_disponibili`), con
  `ricarica` (turni), `ricarica_secondi` (lunga), `usi_fatti`. Ci sono anche l'attacco base e gli usi degli oggetti
  (`ogg:<istanza>`). 403 se l'utente non può far agire quell'entità.
- `POST /api/gesto` `{chi: Bersaglio, abilita?: chiave, nodi?: [id], bersagli?: [Bersaglio], tiri?, modo: "stima"|"applica",
  ipotesi?: {grado?, bonus_danni?, risorse_piene?}}` con `Bersaglio = {tipo: "pg"|"npc"|"creatura", id, lato?:
  "alleato"|"nemico"}` oppure `{tipo: "voce", nome?, hp?, difesa?, evasione?, resistenza?, livello?, rarita?, taglia?,
  lato?}` (con `livello` una creatura della scala: vita, difese e danno vengono dalla scala, e `hp` non serve; senza
  `hp` né `livello` non muore e la sua vita non va nel registro). `lato` vuoto = quello dell'abilità («qualsiasi» =
  nemico). Un giocatore può prendere di mira un PNG o un esemplare; non può ferire il PG di un altro giocatore. Un bersaglio uguale a chi agisce è «su di sé»; senza bersagli l'abilità
  va su chi agisce. Al massimo 20 bersagli. Un'entità «a voce» agisce solo per il Master.
  - **stima** con `abilita` → `{abilita: {id, nome, tipo, testo}, costo, costo_valore, colpire, critico, passi, eventi,
    richieste, paradigma, bersagli: [{cid, nome, stima: {danno|cura|scudo…: [min, max]}, tipo_valore?, min?, max?,
    medio?, lanci?, per_costo?}], tipo_valore?, min?, max?, medio?, lanci?, per_costo?, nota?, avviso?, backlash?}` (i
    campi in fondo sono del primo bersaglio). `medio` conta la probabilità di colpire, i critici (prima della difesa) e i blocchi. Nessuna tabella cambia. **D422**: un'abilità che chi agisce oggi non può
    pagare o che è in ricarica si stima come se potesse, con `avviso` = il perché (applicarla resta 422); per un
    incantesimo `backlash` = il backlash che rischia, senza tiro (`probabilita`, `gravita`, `fascia`, `fascia_nome`,
    `effetto`, `testo_effetto`).
  - **stima** senza `abilita` (il Simulatore) → `{chi: {tipo, id, nome}, risultati: [{id, abilita, tipo, testo, costo,
    costo_valore, colpire, critico, tipo_valore?, min?, max?, medio?, lanci?, per_costo?, passi, bersagli, nota?}]}`,
    dal valore atteso più alto. Ciò che si fa su di sé o su un alleato si stima su chi agisce.
  - `ipotesi` (solo stima, solo Master; altrimenti 403/422): il grado delle abilità, un bonus ai danni in %, chi agisce
    con le risorse piene (e quasi a zero HP per ciò che fa su di sé: si vede la cura intera).
  - **Improvvisare (D401)**: `improvvisato: Definizione` (come nello scontro) al posto di `abilita`. La stima è di
    tutti; applicarlo è del Master (403). L'uso registrato ha `improvvisato: true`, `istanza_id: null`, `definizione`,
    `portatore`. I PG bersaglio che vedono chi lancia ricevono un visto (D403). **D416**: l'improvvisato ha la ricarica
    di un incantesimo del suo livello, legata all'idea (sfere ed effetti): la stessa idea, anche con un altro nome, è
    in ricarica (422) finché non passa il tempo di gioco.
  - **L'attacco base e l'uso di un oggetto** (Serata B2, scelta 5365) entrano nel registro degli usi: `uso` ha
    `gesto: "attacco"|"oggetto"`, `istanza_id: null`, `definizione` `{gesto, nome, oggetto_istanza_id?}`. Il racconto
    della sessione li legge. La nota sulla scheda del bersaglio dice quanto ha ricevuto.
  - **applica** (serve `abilita` o `improvvisato`) → `{esito, eventi, passi, tiri, tiri_a_mano, uso, consumata, note, richieste, bersagli, character?}`:
    il motore esegue, il nucleo riscrive ogni portatore (status, risorse, ricariche dagli usi contati, scudo speso,
    posizione), l'oggetto usato si consuma (D166), l'uso entra nello storico; `character` = la scheda di chi agisce, se
    è un PG. Un giocatore non può ferire il PG di un altro giocatore (403).
  - **I tiri dati a mano** (D369): `tiri` vale per il Master sempre, per un giocatore solo se la regola `dadi_del_tavolo`
    è sì; altrimenti 403 («…i tiri li fa il server…») e nulla cambia. Lo stesso per `POST /api/characters/{id}/abilita`,
    `POST …/oggetti/{istanza}/usa` e `POST /api/scontri/{id}/azione` e `/reazione`. `tiri_a_mano` = le chiavi dei tiri
    presi da `tiri` invece che fatti dal server; il registro riceve la riga «Tiri dati a mano: Colpire 17, Danno 30.»
    (anche nello scontro e nel registro della plancia). `GET /api/gesto/entita` e la risposta di uno scontro portano
    `tiri_a_mano: bool`: se chi chiede può darli (il frontend nasconde «Tiro io i dadi» e «Dadi del tavolo»).
- `POST /api/rettifiche` `{portatore: {tipo: "pg"|"npc"|"creatura", id}, risorsa_id, valore ≥ 0}` (solo Master) →
  `{risorsa: {id, codice, nome}, prima, dopo, character?}`: la risorsa diventa `valore` (mai oltre il massimo), senza
  scudi né difese; nel registro della plancia «Rettifica del Master: HP 2.410 → 100.». 422 se il portatore non possiede
  la risorsa. In uno scontro aperto vale dall'azione dopo (lo scontro rilegge le tabelle, D226).

## Servizio e produzione

- `GET /api/health` → `{"status": "ok"}` senza login. Con `STATISFY_ENV=production` niente `/docs` e `/openapi.json`. Vedi `docs/DEPLOY.md`.

## Seed
In produzione, su un DB nuovo: catalogo, mondo e campagna al giorno 0, senza persone (D726). In sviluppo, se il DB è vuoto: utenti sopra, campagna "Campagna di Alba Chiara" (sessione 15), i 6 PG di `mockup/data.js`
(Kelvin completo con inventario MMORPG: Thanatos a due mani e Spalla del Simbionte equipaggiati → giocatore1, Eric → giocatore2, Corax → 3, Deniel → 4, Connor → 5, Dante → 6), i 3 PNG, quest aperte e questioni (con le decisioni già prese).
Se il DB esiste già, all'avvio una migrazione leggera dà un `id` agli oggetti che non ce l'hanno e sposta il vecchio campo
testuale `stats` in `stats_text` (gli oggetti restano nella borsa; nessuna colonna nuova nel DB: l'inventario è JSON).
Per avere gli oggetti di esempio di Kelvin: `python -m app.seed --reset`.
Lo schema (tabelle e colonne) lo crea e lo aggiorna Alembic all'avvio, con una copia datata del DB prima di ogni migrazione: vedi `backend/README.md`, «Schema del database».

## Oggetti (pacchetto A, revisione 0049)

D159–D163, D168, D169; scelte tecniche 3000–3099 in [OGGETTI_A.md](migrazione/archivio/OGGETTI_A.md). Solo master (403 al
giocatore, che vede le copie del suo PG in `Character.oggetti`). Tutto per id; nulla si cancella dal catalogo: si archivia.

- `GET /api/catalogo/oggetti` → `SezOggetti = {categorie: CategoriaOggetto[], oggetti: DefinizioneOggetto[], slot: SlotDef[],
  statistiche: {id, codice, nome}[]}` (le statistiche non archiviate, per i requisiti). Ogni modifica risponde con la sezione
  intera, più `id` = la voce creata o modificata.
- `POST /api/catalogo/categorie-oggetti` `{nome, descrizione?, genitori?: int[], alias?}` → 201; `PATCH …/{id}` (campi
  presenti); `POST …/{id}/archivia|ripristina`. `genitori` = gli id delle categorie sotto cui sta (D160: anche più d'una;
  nessuno = macro categoria). Sé stessa o un ciclo → 422. Le categorie classificano soltanto (D159).
- `POST /api/catalogo/oggetti` `{nome, descrizione?, categorie?: int[], slot?: SlotKey[][], requisiti?: [{statistica_id,
  valore > 0}], livello_richiesto?: int ≥ 1, valore?: number ≥ 0, peso?: number ≥ 0, durabilita_max?: int ≥ 1,
  impilabile?: bool, slot_incantesimi?: int 1–99, rarita?: chiave di una rarità (D447, revisione 0104; sconosciuta → 422), danno_base?: number ≥ 0 (D456, revisione 0105: il danno base di un'arma, che l'attacco del suo uso legge; vuoto = dalla rarità), alias?}` → 201; `PATCH …/{id}`; `POST …/{id}/archivia|ripristina`. Bastano id e nome (D6): vuoto =
  non definito. `slot` = le alternative, ciascuna l'insieme di slot occupati insieme: `[["anello1"], ["anello2"]]` per un
  anello, `[["manoPrincipale", "manoSecondaria"]]` per un'arma a due mani; slot sconosciuto, alternativa vuota o con uno
  slot ripetuto → 422 (due alternative uguali sono una). Cambiando gli slot, una copia indossata in un'alternativa che
  cambia torna nella borsa. `valore` nella moneta di conto (oggi la corona): si scrive, il programma lo legge solo per
  riscalare quando la moneta di conto cambia (D161, D323). Senza `valore`, un oggetto vale quello della sua rarità
  (`rarita.valore_oggetto`, D457), se la rarità lo dice. Sulla moneta di conto vale sempre 1: un `valore` diverso → 422
  «È la moneta di conto: vale sempre 1…» (D326).
- `GET /api/catalogo/moneta-di-conto` → `{moneta: {id, nome, valore}|null, categoria: {id, nome}|null}` (D323): la
  moneta in cui sono espressi i valori degli oggetti e i cambi dei regni, e la categoria delle valute (di partenza
  Valori, D325), scelte della campagna per id. `PUT /api/catalogo/moneta-di-conto` `{moneta_id, categoria_id?}` → la
  stessa forma più `note`: 404 se l'oggetto o la categoria non c'è; 422 se l'oggetto non sta nella categoria delle
  monete (o in una sua sotto categoria) o non ha un valore > 0. Cambiarla **riscala**: ogni valore si divide per il
  valore della nuova (che diventa 1), e i cambi dei regni espressi nella vecchia si esprimono nella nuova
  («X vale t vecchie» → «X vale t/f nuove»; «la nuova vale t vecchie» → «la vecchia vale 1/t nuove»; se il regno
  ha già quel cambio nella nuova resta il suo, con una nota).
- `GET /api/oggetti/{tipo}/{id}` (`tipo` = `pg`, `npc`, `creatura`) → `{tipo, id, istanze: IstanzaOggetto[]}`.
- `POST /api/oggetti/dai` `{oggetto_id, portatore: {tipo, id}, quantita ≥ 1 = 1}` → `{ids: int[], a: {tipo, id, istanze}}`.
  Un oggetto impilabile si unisce alla pila che il portatore ha nella borsa (stessa durabilità); uno che non si impila
  dà un'istanza per copia (al più 100 per volta). La durabilità parte dalla massima. Oggetto archiviato → 422.
- `POST /api/oggetti/istanze/{id}/sposta` `{portatore: {tipo, id}, quantita?}` → `{id, da, a}`: tutta l'istanza (senza
  `quantita`) o una parte della pila passa al portatore indicato, nella borsa; un impilabile si unisce alla sua pila.
  Più copie di quante ne ha, o lo stesso portatore → 422.
- `DELETE /api/oggetti/istanze/{id}?quantita=` → `{da}`: toglie l'istanza, o `quantita` copie (a zero sparisce).

```ts
CategoriaOggetto = { id; nome; descrizione; alias: string[]; genitori: int[]; figli: int; oggetti: int; archiviata: bool }
DefinizioneOggetto = { id; nome; descrizione; alias: string[]; categorie: int[]; slot: SlotKey[][];
                       requisiti: {statistica_id; codice; valore}[]; livello_richiesto: int|null; valore: number|null;
                       peso: number|null; durabilita_max: int|null; impilabile: bool; copie: int; archiviata: bool;
                       // pacchetto B
                       concessioni: Concessione[]; statistiche: StatisticaFonte[];
                       uso: {abilita_id; nome; consuma: bool; vale_se: "indossato"|"posseduto"} | null;
                       // D456, D457 (revisione 0105): scritto, oppure dalla rarità (D427)
                       danno_base: number|null; effettivi: {valore: number|null; arma: [min, max]|null};
                       dalla_regola: ("valore"|"arma")[] }
```

## Oggetti, pacchetto B (revisione 0050)

D163–D166, D170, D140; scelte 3100–3199 in [OGGETTI_B.md](migrazione/archivio/OGGETTI_B.md).

- `GET /api/catalogo/oggetti` aggiunge `concedibili` ({abilita, status, oggetti}: come negli editor delle altre fonti),
  `statistiche_catalogo`, `usi` (le abilità che possono essere l'uso: attive, skill e incantesimi, D174:
  `{id, nome, tipo, archiviata}[]`), `stati` (`["indossato", "posseduto"]`: il primo è quello che l'editor propone),
  `vincolata_proposta` (`true`, D172: come nasce una concessione di abilità o status che non lo dice).
- `PATCH /api/catalogo/oggetti/{id}/comportamenti` (solo master) `{statistiche?: [{statistica_id, valore, vincolata,
  vale_se?}], concessioni?: [{id?, oggetto_id, vincolata, parametri?, limite_consegne?, vale_se?}], bonus?: [{nome?,
  descrizione?, vincolata?, modificatori, vale_se?}], uso?: {abilita_id, grado?, consuma = false, vale_se?, cariche?, ricarica_s?} | null}` →
  la sezione, più `id` e `note`. Ogni campo presente sostituisce l'elenco intero. `vale_se` vuoto = `indossato` (D164);
  per l'uso, vuoto = `indossato` se l'oggetto si indossa, altrimenti `posseduto`. `vincolata` non indicata in una
  concessione o in un bonus = `true` per un'abilità o uno status (D172), `false` per un oggetto concesso (D170).
  `uso.abilita_id` deve essere un'abilità che si usa: un'attiva, una skill o un incantesimo con una meccanica non
  passiva (422 altrimenti; un miracolo no). `uso.grado` (1–99, vuoto = 1, D174, revisione 0051) = il grado a cui
  l'oggetto la esegue, anche nelle sfere di un incantesimo: il grado di chi lo usa non conta. Una concessione
  non vincolata di un oggetto (e una riga di statistica non vincolata) si consegna una volta per personaggio e per
  definizione, salvo un `limite_consegne` scritto (D173). Una concessione «posseduto» porta l'`avviso` «vale anche
  dalla borsa».
- `vale_se` vale per ogni concessione e riga di statistica, ma solo una fonte che ha stati (un oggetto) lo accetta: su un
  titolo, una classe, un dio… → 422. Ogni editor delle fonti può concedere **oggetti** (D170): `oggetto_id` = la
  definizione, `parametri: {quantita?: int ≥ 1}` (vuota = 1), mai `vincolata` (422): si consegnano una volta, quando si
  riceve la fonte. D458 (revisione 0105): `quantita_max?` (≥ `quantita`, altrimenti 422: una quantità a caso fra le
  due) e `probabilita?` (0 < p ≤ 100, in %; vuota = sempre: un drop raro che, non uscito, è consegnato senza oggetti). La classe non ha più `equip_iniziale`; `GET /api/classi/creazione` → `equip: string[]` (i nomi degli
  oggetti che la classe concede).
- Proprietario del PG o Master:
  - `POST /api/characters/{id}/oggetti/{istanza}/indossa` `{alternativa?: int ≥ 1}` → `{character, tolte: int[], note}`:
    l'istanza occupa tutti gli slot dell'alternativa (vuota = la prima con gli slot liberi, altrimenti la prima); ciò che
    occupava uno di quegli slot torna nella borsa (`tolte`). I requisiti non vietano nulla. Senza slot o alternativa
    fuori elenco → 422.
  - `POST …/{istanza}/togli` → `{character, note}` (non indossata → 422).
  - `POST …/{istanza}/usa` `{bersaglio?: TargetIn, tiri?}` → `{character, eventi, passi, tiri, consumata: bool, note}`:
    l'abilità attiva della definizione, con la strada di «Usa abilità» (status, ricarica dell'abilità D86, risorse);
    poi, se l'uso ha la carica sull'istanza, una carica in meno (D166: la ricarica parte al primo uso fatto con tutte
    le cariche e alla fine tornano tutte; il tempo che passa la fa scalare, anche 6 s a ogni fine turno in scontro), e
    se l'uso consuma, una copia in meno (a zero l'istanza sparisce). Senza uso, o «mentre indossato» e non indossata, o
    senza cariche → 422 (anche in scontro, prima dell'azione). La copia mostra `uso.cariche_istanza` = {max,
    disponibili, spese, ricarica_s, ricarica_tot_s}. `POST …/{istanza}/usa/anteprima` → `{stima, passi, richieste, colpire}`.
  - D180: `GET …/oggetti/destinatari` → `{pg: [{id, nome}]}` (gli altri PG; D504: al giocatore solo quelli che il suo
    PG conosce, cioè compagni di gruppo, PG nei legami che vede, PG rivelati dalla visione; il Master li vede tutti); `POST …/{istanza}/passa` `{pg_id,
    quantita?}` → `{character, note}`: l'istanza (o `quantita` copie della pila) passa a un altro PG, nella sua borsa
    (lo stesso PG → 422, PG che non c'è → 404). D481: chi dà tocca chi riceve e la copia, chi riceve la copia
    (`/api/presenti/contatti`); se nasce un contatto, una nota lo dice. `POST …/{istanza}/butta` `{quantita?}` → `{character, note}`: tutta
    l'istanza o una parte della pila esce dall'inventario. Un'istanza che non è del PG → 404.
  - I `requisiti_mancanti` di ogni copia si calcolano senza ciò che quell'oggetto dà finché lo si ha (D177).
- Solo master, per ogni portatore: `POST /api/oggetti/istanze/{id}/indossa` `{alternativa?}` → `{tolte, a, note}`,
  `POST /api/oggetti/istanze/{id}/togli-di-dosso` → `{a, note}`. Anche `dai`, `sposta` e `DELETE` rispondono con
  `note` (ciò che il portatore ha ricevuto o perso perché l'oggetto è una fonte).
- In scontro, ogni istanza con un uso che vale adesso è un'azione del PG: `id` = `"ogg:<istanza>"`, `abilita_id` =
  l'abilità dell'uso, `istanza_id` null; ricarica e usi sulla chiave dell'abilità (D86). Usarla consuma come sopra. Chi
  ha un'arma pronta (un uso di tipo `attacco`) non ha l'attacco base (D165).

```ts
IstanzaOggetto += { slot: SlotKey[][];   // le alternative della definizione
                    requisiti_mancanti: {statistica_id: int|null; codice: string; richiesto; attuale}[];  // D10, D30
                    concede: string[];   // i testi di ciò che dà
                    uso: {abilita_id; nome; consuma; vale_se; usabile: bool} | null }
Concessione += { vale_se: "indossato"|"posseduto"|null }   StatisticaFonte += { vale_se }
```

## Missioni (`/api/missioni`, D244–D284, revisioni 0060–0065)

Tutto passa da `app/missioni.py`. Leggono tutti, ciascuno ciò che conosce (D250); scrive solo il Master (D246: 403 al
giocatore), tranne le offerte di condivisione fra giocatori (D267), i report al committente (D279) e prendersi una
missione conosciuta (D280). Un id fuori dagli interi di SQLite è un elemento che non c'è (404, scelta 3947; prima 422). Errori: 404 se l'elemento non c'è (o il giocatore
non lo conosce), 409 se un limite è raggiunto, una condizione non è spuntata, un finale è scaduto o la partecipazione è
chiusa, 422 per dati non validi.

```ts
Entita = {tipo: "pg"|"npc"|"creatura"|"gruppo"|"voce"|"mondo"|"nessuno"|"assente"; id: int|null; nome; presente: bool;
          voce_tipo?}                 // "assente" = c'era e non c'è più (resta il nome di allora, D263)
Ricompensa = {id; testo; voce: {id, nome, tipo}|null; rarita|null; rarita_nome; quantita: int|null; per_ciascuno: bool;
          durata_s: int|null /* D272: per uno status; vuota = la suggerita */}
Obiettivo = {id; testo; ordine; conteggio: int; conteggio_totale: int|null; segreto; rivelato; spuntato; spuntato_at;
             spuntato_ora: int|null (D387: l'ora di gioco della spunta)}
Finale = {id; titolo; descrizione; ordine; fallimento: bool; committente: Entita & {vivo: bool}; segreto; rivelato;
          scadenza_s: int|null; scade_a: int|null /* ora dell'orologio della campagna, D261 */;
          secondi_rimasti: int|null /* da adesso */; calendario: {secondi, testo, date}|null /* D380 */;
          stato: "aperto"|"scaduto"|"raggiunto"; scadenza_vista;
          condizioni: int[] /* id degli obiettivi */; pronto: bool; ricompense: Ricompensa[];
          apre_missione: {id, titolo}|null}
Partecipazione = {id; missione_id: int|null; missione_titolo /* di allora */; titolare: Entita /* pg, gruppo, regno (D310) o assente */;
          stato: "aperta"|"chiusa"; aperta_at; chiusa_at; aperta_ora; chiusa_ora|null /* orologio, D261 */;
          secondi_trascorsi; incassano: "apertura"|"chiusura"|null; capogruppo: {tipo, id, nome}|null;
          successiva: "aperta"|"scartata"|null /* D259 */;
          obiettivi: Obiettivo[]; finali: Finale[]; finale_raggiunto: {id, titolo, fallimento}|null;
          membri_apertura, membri_chiusura: {tipo /* o "assente" */, id|null, nome}[]; ricompense: Ricompensa[] /* vere */;
          resoconto?: {...} /* solo Master */; concessioni?: Concessione[] /* solo Master: della sola partecipazione, D273 */;
          riferita: bool /* D279: chi guarda ne è solo committente: obiettivi e «pronto» dall'ultimo report ricevuto */;
          report?: Report[] /* D279: il Master tutti, il giocatore quelli mandati o ricevuti dai suoi PG */}
Report = {id; da: Entita /* o "assente" */; a: Entita /* il PG committente */; obiettivi: {id, testo, spuntato, conteggio,
          conteggio_totale, segreto}[] /* la fotografia di ciò che chi manda conosceva */; nota; creato_at; ora; calendario}
Missione = {id; titolo; rarita /* D275: necessaria */; rarita_nome; livello_consigliato|null; descrizione|null; origine: Entita;
          max_chiusure|null; max_per_titolare|null; pubblica; creata_at; chiusure: int; allegati: (Entita & {nota})[];
          obiettivi: Obiettivo[] /* modello */; finali: Finale[] /* modello */; partecipazioni: Partecipazione[];
          conoscenza?: {id, pg: Entita|null, gruppo: Entita|null, missione_id, obiettivo_id, finale_id, conosce}[];
          concessioni?: Concessione[] /* solo Master: ciò che concede finché è aperta, D253 */}
Avviso = {tipo: "finale_scaduto"|"nessun_finale_aperto"|"committente_morto"|"missione_successiva"; evidente: bool;
          missione_id; partecipazione_id; finale_id|null; apre_missione_id? /* missione_successiva */; testo}
Offerta = {id; stato: "aperta"|"accettata"|"rifiutata"|"ritirata"; creata_at; decisa_at|null; partecipazione_id;
          nata_id|null; con_progresso: bool /* D274 */; missione: {id, titolo, rarita, rarita_nome, descrizione}|null;
          da: Entita; a: Entita /* un PG o un gruppo, D274 */; decide: Entita|null /* D278: per un gruppo, il capogruppo PG
          che la decide; null = qualunque membro */}
```

- `GET /api/missioni` → `{missioni: Missione[], offerte: Offerta[], avvisi?: Avviso[], storico: Partecipazione[],
  ora_gioco: int}`. `ora_gioco` = l'ora dell'orologio della campagna, a tutti (D261, scelta 3930). Il Master: tutte,
  con gli avvisi e le partecipazioni chiuse di missioni eliminate (`storico`, D263). Il giocatore: le missioni che un suo PG conosce; di ognuna gli obiettivi e i finali conosciuti
  e solo le partecipazioni di cui un suo PG è titolare o committente di un finale (D274); niente `resoconto`,
  `conoscenza` né `concessioni`; `apre_missione` vuoto se la successiva non la conosce; le offerte fatte o ricevute dai
  suoi PG o fatte al gruppo di un suo PG; `storico` = le sue partecipazioni chiuse di missioni eliminate (titolare, o
  fra i membri all'apertura o alla chiusura), con ciò che conosceva e senza `resoconto` (scelta 3906). Solo i PG
  leggono le missioni (D271).
- `GET /api/missioni?pg_id=` → `{missioni, offerte, storico, ora_gioco}` (scelta 3928): ciò che conosce quel PG
  soltanto, con le regole del giocatore: le sue missioni, le offerte fatte o ricevute da lui o dal suo gruppo, la sua
  storia. Il giocatore per un suo PG (404 per gli altri); il Master per ogni PG, e vede come il giocatore (niente
  `avvisi`, `resoconto`, `conoscenza`, `concessioni`).
- `GET /api/missioni/destinatari` (ogni utente) → `{pg: [{id, nome, giocatore}], gruppi: [{id, nome}], regni: [{id,
  nome}]}` (scelta 3929): a chi si può offrire una missione: i PG degli altri giocatori (il Master: tutti), i gruppi e
  i regni in un cui seggio con la facoltà `estende_missioni` siede un PG del giocatore (D274, D322; il Master: tutti
  i regni non archiviati). Solo i nomi.
- `GET /api/missioni/{id}` → `Missione` (stesse regole; 404 se il giocatore non la conosce).
- `GET /api/missioni/voci` (Master) → `{voci: [{id, nome, tipo, tipo_nome, si_da, quantita, durata, durata_necessaria}], concedibili}`
  (scelta 3910): le voci del catalogo non archiviate, per gli allegati e le ricompense dell'editor, con ciò che il loro
  tipo dichiara (si dà a un personaggio, in più copie, dura un tempo; `durata_necessaria`, D284: come ricompensa la durata
  va scritta, uno status «finché l'origine lo mantiene»); `concedibili` come per ogni editor di fonti.
- `GET /api/missioni/avvisi` (Master) → `{avvisi}`: un finale scaduto non ancora visto; nessun finale aperto
  (`evidente` se c'erano finali e sono scaduti tutti); il committente di un finale aperto morto (un PNG morto nella
  partita della campagna) o sparito; la missione successiva proposta da un finale raggiunto e non ancora decisa (D259).
- `POST /api/missioni` (Master) `{titolo 1–120, rarita, livello_consigliato? 1–10000, descrizione? ≤5000,
  origine?: {tipo: "pg"|"npc"|"mondo", id?}, max_chiusure? 1–999, max_per_titolare? 1–999, pubblica?, allegati?:
  [{tipo: "pg"|"npc"|"creatura"|"voce", id, nota? ≤200}] ≤50}` → 201 `Missione`. Allegati doppi si tengono una volta.
  **La rarità è necessaria** (D275): senza, vuota o `null` → 422 «La rarità della missione è necessaria…».
- `PATCH /api/missioni/{id}` (Master): gli stessi campi, solo quelli indicati (`allegati` = l'elenco intero) → `Missione`.
  `rarita: null` → 422 (D275).
- `DELETE /api/missioni/{id}` (Master) → 204: le partecipazioni aperte se ne vanno (e ciò che concedevano), le chiuse
  restano nello `storico` con il titolo di allora (D263).
- `PUT /api/missioni/{id}/concessioni` (Master) `{concessioni?: RigaIn[] (l'elenco intero), bonus?: BonusIn[]}` →
  `Missione & {note}` (D253, D264): ciò che la missione concede a chi detiene una sua partecipazione aperta, con le
  righe e i bonus di ogni fonte (vedi le concessioni). Sempre vincolate: `vincolata: false` → 422. Chi la detiene già le
  riceve subito; chiusa o tolta la partecipazione, o uscito dal gruppo, smettono di valere. Le ricevono solo i PG
  (D271: un PNG del gruppo no).
- `PUT /api/missioni/partecipazioni/{pid}/concessioni` (Master), lo stesso corpo → `Missione & {partecipazione_id,
  note}` (D273): ciò che concede una sola partecipazione, ai soli suoi titolari, finché è aperta (409 se è chiusa); la
  partecipazione le mostra in `concessioni`; tolta, se ne vanno con lei.
- `POST /api/missioni/{id}/partecipazioni` (Master) `{titolare: {tipo: "pg"|"gruppo"|"regno", id}, incassano?}` → 201
  `Missione & {partecipazione_id}`: obiettivi e finali modello copiati (condizioni e ricompense comprese; ogni scadenza
  è l'ora di adesso più `scadenza_s`; un obiettivo a conteggio già pieno nasce spuntato, D258), istantanea dei membri.
  `incassano` solo per un gruppo (422). 409 se un limite è raggiunto.
- `PATCH /api/missioni/partecipazioni/{pid}` (Master) `{incassano: "apertura"|"chiusura"|null}`; `DELETE …/{pid}` (Master)
  → `Missione`: annulla la partecipazione.
- `POST /api/missioni/partecipazioni/{pid}/chiudi` (Master) `{finale_id, incassano?, chiude_pg_id?, ricompense?:
  RicompensaIn[]}` (D310: per la missione di un regno `chiude_pg_id` è il PG che la chiude e incassa ogni ricompensa,
  scritto nel resoconto come `chiusa_da`; senza è un 422, e per un altro titolare è un 422) →
  `Missione & {note: string[], consegne: Consegna[], successiva: {id, titolo}|null}`. 409 se la partecipazione è
  chiusa, il finale è scaduto, una sua condizione non è spuntata, il finale non è un fallimento e `max_chiusure` è già
  raggiunto, il titolare è un gruppo il cui party è cambiato dall'apertura senza la scelta di chi incassa, o c'è una
  ricompensa «una sola» con una voce e il gruppo non ha un capogruppo PG. **Le ricompense con una voce arrivano davvero**
  (D262): «per ciascuno» a ogni PG di chi incassa, «una sola» al capogruppo (o al PG titolare), con il `dai` del tipo di
  voce (`richieste_catalogo.dai_voce`); un testo resta un testo. `Consegna = {ricompensa_id, voce_id, voce, a: {tipo, id,
  nome}, consegnata: bool, note: string[]}`: ciò che non si è potuto dare resta con il motivo. Scrive `resoconto` =
  `{finale_id, finale, fallimento, obiettivi, obiettivi_fatti, segreti: {obiettivi, finali}, segreti_rivelati:
  {obiettivi, finali}, finali_scaduti, secondi_impiegati, incassano: [{tipo, id, nome}], capogruppo, consegne}`. Se il
  finale apre una missione successiva **non la apre** (D259): `successiva` la nomina ed è un avviso. **D284**: una
  ricompensa con una voce che vuole la durata scritta (`durata_necessaria`) senza `durata_s` → 422 con il motivo, qui e
  nelle ricompense probabili di `POST`/`PATCH …/finali`.
- `POST /api/missioni/partecipazioni/{pid}/successiva` (Master) `{apri: bool, incassano?}` → la missione successiva
  (`Missione & {partecipazione_id: int|null}`): `apri` = la apre per lo stesso titolare com'è adesso (il Master può
  averla ritoccata con `PATCH`), altrimenti la scarta. 409 se non c'è una successiva da decidere.
- `RicompensaIn = {testo? ≤200, voce_id?, rarita?, quantita? ≥1, per_ciascuno? (vero)}`: almeno un testo o una voce;
  `quantita` conta solo per una voce che si dà in più copie (un oggetto). `durata_s? 1–3.153.600.000` (D272) solo per
  una voce che dura (uno status; 422 altrimenti): senza, lo status arriva con la durata suggerita dal catalogo (una
  suggerita «finché l'origine lo mantiene» resta addosso, con una nota). Incassano solo i PG (D271).
- `POST /api/missioni/obiettivi` (Master) `{missione_id | partecipazione_id, testo 1–300, conteggio_totale?, conteggio?,
  segreto?}` → 201 `Missione & {obiettivo_id}`. `PATCH /api/missioni/obiettivi/{oid}` `{testo?, conteggio_totale?,
  conteggio?, spuntato?, rivelato?, ordine?}`; `DELETE …/{oid}` → `Missione`. In una partecipazione il conteggio che
  arriva al numero spunta (D258); `spuntato: false` la toglie (e vince sul conteggio della stessa modifica). Su una
  partecipazione chiusa → 409.
- `POST /api/missioni/finali` (Master) `{missione_id | partecipazione_id, titolo, descrizione?, fallimento?,
  committente?: {tipo: "pg"|"npc"|"mondo"|"nessuno", id?}, segreto?, scadenza_s? (secondi di gioco), apre_missione_id?,
  condizioni?: int[] (obiettivi dello stesso proprietario), ricompense?: RicompensaIn[]}` → 201 `Missione & {finale_id}`.
  `PATCH /api/missioni/finali/{fid}`: gli stessi campi più `rivelato`, `secondi_rimasti` (la scadenza diventa adesso
  più questi secondi; 0 = scade adesso), `scadenza_vista`, `ordine`; dare secondi a un finale scaduto lo riapre.
  `DELETE …/{fid}` → `Missione`.
- `PUT /api/missioni/conoscenza` (Master) `{pg_id | gruppo_id, missione_id | obiettivo_id | finale_id, conosce:
  true|false|null}` → `Missione`: il PG, o i membri del gruppo (D266), conoscono o non conoscono l'elemento; `null`
  torna alla regola di partenza (titolari, chi l'ha aperta, tutti se pubblica; i segreti nessuno finché non sono
  rivelati). La riga del PG vince su quella del suo gruppo.
- `POST /api/missioni/partecipazioni/{pid}/condividi` (il giocatore di un PG che ha accesso: titolare, membro del
  gruppo titolare o committente di un finale della partecipazione; anche il Master) `{da_pg_id, a_pg_id | a_gruppo_id
  | a_regno_id, con_progresso? (falso)}` → 201 `Offerta` (D267, D274; a un regno solo se `da_pg_id` siede in un suo
  seggio con la facoltà `estende_missioni`, altrimenti 409, e l'offerta la decidono i giocatori dei PG che siedono
  nei seggi con la facoltà, D322). 404 se `da_pg_id` non è suo o non ha accesso; 422 se non c'è
  esattamente un destinatario, se `a_pg_id` è dello stesso giocatore o il destinatario non esiste; 409 se la
  partecipazione è chiusa, se c'è già un'offerta aperta per quel destinatario, se quel PG la tiene già o se il gruppo
  ne è già il titolare.
- `POST /api/missioni/partecipazioni/{pid}/report` (il giocatore di un PG che la tiene: titolare o membro del gruppo
  titolare; anche il Master) `{da_pg_id, a_pg_id?, nota? ≤2000}` → 201 `Missione & {report_id}` (come la vede chi lo
  manda; D279): la fotografia degli obiettivi che `da_pg_id` conosce adesso e la nota, al PG committente di un finale
  che conosce (senza `a_pg_id`: l'unico). 404 se il PG non è suo o non ha accesso; 422 se è solo committente, se
  `a_pg_id` non è un committente PG di un finale che conosce, o se i committenti sono più di uno e manca `a_pg_id`; 409
  se la partecipazione è chiusa o non ha committenti PG.
- `POST /api/missioni/{id}/prendi` (ogni utente) `{pg_id, per_gruppo? (falso)}` → 201 `Missione & {partecipazione_id}`
  (come la vede chi la prende; D280): si apre la partecipazione del PG, o del suo gruppo, a una missione che il PG
  conosce. 404 se il PG non è suo o non conosce la missione; 422 se `per_gruppo` e il PG non è in un gruppo; 409 se per
  il gruppo decide il capogruppo (D278, lo nomina), se il titolare ne ha già una aperta o per i limiti della missione.
- **D509 (revisione 0123), le missioni dopo il tavolo.**
  - `POST /api/missioni/finali` e `PATCH /api/missioni/finali/{fid}` accettano `exp_pct?` (0–100000, % di un livello;
    0 o null = nessuna); il `Finale` ha `exp_pct` (copiato nella partecipazione all'apertura).
  - `POST /api/missioni/partecipazioni/{pid}/chiudi` accetta anche `exp_pct?` (vuoto = quello del finale, 0 = nessuna
    EXP), `obiettivi_aperti?: [{obiettivo_id, esito: "non_fatto"|"fatto"|"nuova"}]` (chi non è detto resta non fatto;
    «fatto» si spunta prima di guardare le condizioni del finale) e `apri_nuova? (vero)`. L'EXP arriva intera a ogni
    PG che incassa (`ricompense.dai_exp`: level up, risorse piene, la riga del registro; una riga `ricompensa` con
    `partecipazione_id`). Gli obiettivi «nuova» vanno in **una** missione nuova («… (seguito)», stessa rarità, livello e
    origine), aperta subito per lo stesso titolare con `apri_nuova`. La risposta ha in più `exp: [{pg, pct, livello,
    saliti, riga}]` e `nuova: {id, titolo, partecipazione_id} | null`; il resoconto `exp` e `obiettivi_aperti: [{id,
    testo, esito, missione_id?}]`. 422 per un obiettivo deciso due volte, già fatto o di un'altra partecipazione; 409 se
    una condizione del finale resta aperta.
  - `GET /api/missioni` e `GET /api/missioni?pg_id=` hanno `offerte_png: OffertaPng[]` (le aperte: il giocatore quelle
    ai suoi PG, il Master tutte); `Missione` per il Master ha `offerte_png` (tutte, anche rifiutate e ritirate, dalla più
    nuova). `OffertaPng` = `{id, stato, nota, creata_at, decisa_at, ora, calendario, partecipazione_id, missione: {id,
    titolo, rarita, rarita_id, rarita_nome, descrizione, livello_consigliato}, da: EntitaM (il PNG, «assente» se non c'è
    più), a: EntitaM (il PG)}`. Finché è aperta il PG conosce la missione.
  - `POST /api/missioni/{id}/offerte-png` (Master) `{a_pg_id, da_npc_id, nota? ≤300}` → 201 `Missione &
    {offerta_png_id}`. 422 se il PG o il PNG non esistono; 409 se c'è già un'offerta aperta per quel PG o se il PG l'ha
    già in corso. Dopo un rifiuto o un ritiro si offre di nuovo (una riga nuova).
  - `POST /api/missioni/offerte-png/{oid}` `{esito: "accetta"|"rifiuta"|"ritira", per_gruppo? (falso)}` →
    `OffertaPng`. Accetta o rifiuta il giocatore del PG (o il Master); ritira solo il Master (404 agli altri). «Accetta» è
    `POST /api/missioni/{id}/prendi` (D280: per il gruppo decide il capogruppo, i limiti della missione, 409) e
    l'offerta ricorda `partecipazione_id`; 409 se è già decisa.
    D525: dopo «rifiuta» il PG conosce ancora la missione, ferma al rifiuto: per il giocatore la missione ha `ferma_al`
    (l'ora vera del rifiuto; obiettivi, finali e `chiusure` come erano allora; null se la conosce per un'altra via), e
    `POST /api/missioni/{id}/prendi` risponde 409 finché il Master non la offre di nuovo.
- `GET /api/missioni/offerte` → `{offerte: Offerta[]}` (il Master tutte, il giocatore quelle dei suoi PG e quelle fatte
  al gruppo di un suo PG).
- `POST /api/missioni/offerte/{oid}` `{esito: "accetta"|"rifiuta"|"ritira"}` → `Offerta`: accetta o rifiuta il giocatore
  del PG che la riceve (per un gruppo il giocatore del capogruppo, D278; senza capogruppo PG un giocatore che vi ha un
  PG), ritira chi l'ha fatta (il Master tutto; 404 agli altri; 409 se è già chiusa o, a un membro del gruppo, se la
  decide il capogruppo). Accettata nasce la partecipazione del PG o del gruppo (`nata_id`), entro i limiti della
  missione (409), copiata da quella condivisa: un segreto resta segreto, rivelato per chi riceve se chi condivide lo
  conosce; ciò che non conosce arriva segreto e non rivelato; con `con_progresso` spunte e conteggi sono quelli di
  adesso (offerta da un committente che non la tiene: quelli dell'ultimo report che ha ricevuto, D279; senza report da
  capo), altrimenti da capo; le scadenze sono le stesse.
- `POST /api/missioni/proposte` (ogni utente; il giocatore per un suo PG, 404 altrimenti) `{pg_id, titolo, descrizione?,
  rarita, livello_consigliato?, motivazione? ≤2000}` → 201 `Ticket` (`decisione_tipo: "missione"`, D254), con i tetti
  delle richieste; senza rarità → 422 (D275). Accettata (anche modificata) da `POST /api/tickets/{id}/decisione`: nasce
  la missione con origine il PG e una partecipazione aperta per lui; `esito.risultato` = `{missione_id,
  partecipazione_id, titolo, pg_id}`. Accettarla senza rarità (una richiesta di prima, o il contenuto modificato senza)
  → 422 che chiede di sceglierla con «Accetta con modifiche».
- **L'orologio della campagna** (D261): `POST /api/tempo/avanza` e `POST /api/forge/party/rest` lo fanno avanzare dei
  loro secondi (salvo `muove_orologio: false`, D268), il «Turno successivo» di un incontro di 6, lo scontro strutturato
  di 6 per ogni round passato; la fine turno sulla scheda no. «Annulla» dello scontro toglie i secondi che l'azione
  annullata aveva fatto passare (D270). Ogni volta che si muove i finali la cui ora di scadenza è passata sono
  scaduti, e quelli scaduti la cui ora torna nel futuro si riaprono (solo nelle partecipazioni aperte).
  `GET /api/tempo/orologio` (Master) → `{ora_gioco, calendario: {secondi, testo, date}}` (D380: i calendari);
  `PUT /api/tempo/orologio` lo regola (D269, vedi il tempo fuori dagli scontri). Parte dal giorno 100 (D269).
- **Il capogruppo** (D251): `PATCH /api/gruppi/{id}` `{capogruppo: {tipo, id} | null}` (uno dei membri, 422 altrimenti);
  ogni gruppo in `GET /api/gruppi` porta `capogruppo: {tipo, id, nome} | null`.

## Regni (`/api/regni`, D289–D326, revisioni 0067, 0068 e 0069; D489, revisione 0113)

Tutto passa da `app/regni.py`. Scrive solo il Master (403 al giocatore); il giocatore legge `partenza` e `pubblici`
(D291, D308). Errori: 404 se l'elemento non c'è, 409 per un conflitto (un vassallo che ha già un signore, una
relazione già finita, un innesco non ancora scattato, un possedimento che il titolare tiene già), 422 per dati non
validi. Chi tiene, chi è vassallo, chi amministra, chi siede: `Chi = {tipo: "pg"|"npc"|"regno"|"seggio", id}` (i tipi
ammessi dipendono dal ruolo). Le ore sono quelle dell'orologio della campagna (D261), in secondi di gioco.

```ts
Breve = {id; nome}
Entita = {tipo: "pg"|"npc"|"regno"|"seggio"; id; nome}
Relazione = {id; regno: RegnoBreve; altro: RegnoBreve; tipo: Breve; dall_ora; all_ora|null; in_corso;
             pubblica?; vista?; nota?}           // pubblica, vista, nota: solo Master
Seggio = {id; regno_id; nome; descrizione; ordine; titolo: Breve|null; legge: {id, nome, descrizione, flag}|null;
          mandato_s|null /* null = a vita */; occupante: Entita|null; insediato_ora|null; scade_ora|null;
          secondi_rimasti|null; calendario|null; elettori: {tipo: "seggio"|"gruppo", id, nome}[];
          facolta: string[] /* D322: codici, oggi "estende_missioni" */}
Accesso = "aperto"|"consigliato"|"chiuso"|"nascosto"   // D489: l'accesso alla creazione ("aperto" il predefinito)
Carta = {stile; atmosfera; adatto_a; colore /* #rrggbb o "" */; icona /* il vocabolario delle classi, o "" */}
Regno = {id; nome; descrizione; opportunita; chiave|null; archiviato; alias: string[]; accesso: Accesso; motivo;
         ...Carta; forma_governo: Breve|null;
         culto: Breve|null /* D314: il maggioritario (quota più alta; null se nessuno o alla pari) */;
         culti: {dio_id, nome, quota}[]; moneta: Breve|null /* D311, D323: la sua, la moneta di conto se non
         definita, null se baratto */; baratto: bool; moneta_definita: bool; capitale: Breve|null;
         popoli: {razza_id, nome, quota}[]; mercato: {id, verso: "produce"|"cerca", oggetto_id|null, categoria_id|null,
         nome, nota}[]; cambi: {id, moneta_id, moneta, in_moneta_id, in_moneta, tasso}[]; relazioni: Relazione[];
         seggi: Seggio[]}
RegnoDettaglio = Regno & {possedimenti: Possedimento[]; dominio: Dominio; vassallaggi: Vassallaggio[];
         inneschi: Innesco[]; storia: Evento[]}
Possedimento = {id; nome; descrizione; tipo: Breve; contenitore: Breve|null; titolare: Entita|null;
         terra_di_nessuno: bool /* D304 */; amministratore: Entita|null /* D307 */; capitale: bool;
         portata|null /* la sua o quella del tipo */; portata_propria|null; misure: {misura_id, nome, valore}[];
         posizione: Posizione|null; posizioni?: Posizione[]; storia?: Evento[]; contiene?: Breve[]}
Posizione = {piano: Breve; x; y; da_ora; a_ora|null}
Dominio = {titolare: Entita; possedimenti: {id, nome, tipo}[]; vassalli: (Dominio & {vassallaggio_id})[];
         statistiche: {misura_id, nome, base, valore, modificatori: {id, misura_id, misura, tipo, valore, fonte}[]}[];
         province: {con_nome: {id, nome, tipo}[]; emerse: {tipo_id, tipo, quante, da_tipo, conta, soglia}[]}}
Vassallaggio = {id; vassallo: Entita; signore: Entita; dall_ora; all_ora|null; in_corso; nota; contratto: Innesco[]}
Innesco = l'innesco unico di `/api/inneschi` (D358, sotto)
Evento = {id; ora; creato_at; genere: "passaggio"|"insediamento"|"registrazione"; regno_id|null;
         possedimento_id|null; seggio_id|null; innesco_id|null; da; a; dati; nota}
Avviso = {tipo: "mandato_scaduto"|"occupante_morto"|"seggio_vacante"|"innesco"|"relazione"; regno_id; testo;
         seggio_id?; successione?: Successione; innesco_id?; scatti?; dovuto?; missione_id?; relazione_id?}
Successione = {seggio_id; seggio; legge: Breve|null; elettori: {tipo, id, nome, via}[]; candidati: {tipo, id, nome, via}[];
         decide: "elettori"|"master"; giocatori_fra_elettori: bool; testo}
```

Per ogni utente:
- `GET /api/regni/partenza` → `{id, nome, descrizione, opportunita, accesso, motivo, ...Carta}[]`: i regni non
  archiviati della creazione (D291, D489). Si scelgono quelli aperti e consigliati; un regno chiuso si vede con il
  `motivo`. Al giocatore un regno nascosto arriva come un posto «????»: `{id: null, nome: null, accesso: "nascosto"}`
  con testi e carta vuoti, in fondo all'elenco. Il Master riceve tutti i regni per intero.
- `GET /api/regni/pubblici`, `GET /api/regni/pubblici/{id}` → `{id, nome, descrizione, opportunita, forma_governo,
  culto, culti, moneta, baratto, moneta_definita, popoli, seggi: {id, nome, occupante: {tipo, nome}|null}[], relazioni: Relazione[]}`: ciò che
  un giocatore sa (D308): le relazioni pubbliche in corso, senza dominio, possedimenti, mercato e storia. Un regno
  archiviato è 404. D481: il giocatore che guarda un regno con il suo PG lo legge al presente del PG (una lettura nel
  registro dei tocchi). D489 (revisione 0114): un regno nascosto che il PG con cui si guarda non conosce (vedi «Il
  regno nascosto nella visione») è nell'elenco un posto «????» in fondo (`{id: null, nome: "????", nascosto: true}`,
  tutto il resto vuoto) e il suo dettaglio un 404 come un regno che non c'è; dove un regno visibile lo nomina (una
  relazione) è `{id: null, nome: "????", nascosto: true, archiviato: false}`. Il Master senza `pg_id` vede tutto.
- `GET /api/regni/pg/{char_id}`: anche qui i regni nascosti che il PG non conosce (cittadinanza negata dal Master,
  partenza, signore, il nome in un testo) sono «????»; il Master vede tutto.

Solo il Master:
- `GET /api/regni` → `Regno[]`; `POST /api/regni` `{nome, descrizione?, opportunita?, chiave?, accesso?, motivo?,
  stile?, atmosfera?, adatto_a?, colore?, icona?}` → `RegnoDettaglio` (201);
  `GET /api/regni/{id}` → `RegnoDettaglio`; `PATCH /api/regni/{id}` `{nome?, descrizione?, opportunita?, chiave?,
  forma_governo_id?, moneta_id?, baratto?, archiviato?, accesso?, motivo?, stile?, atmosfera?, adatto_a?, colore?,
  icona?}` → `RegnoDettaglio` (D489: null o vuoto = non scritto, spazi ridotti; `accesso` fuori dai quattro, o null,
  è un 422; il colore `#rrggbb`, scritto minuscolo; l'icona fuori dal vocabolario delle classi è un 422;
  stile ≤ 40, motivo, atmosfera e adatto a ≤ 200 caratteri. D311: una moneta toglie il baratto,
  il baratto toglie la moneta, tutte e due insieme sono un 422; né l'una né l'altro = non definita, la moneta di
  conto, D323; `moneta_id` deve essere una valuta, un oggetto di Valori o di una sua sotto categoria: se no 422, D325;
  `culto_id` non c'è più: 422).
- `PUT /api/regni/{id}/popoli` `[{razza_id, quota: 1-100}]` (somma ≤ 100); `PUT /api/regni/{id}/culti`
  `[{dio_id, quota: 1-100}]` (D314, somma ≤ 100, l'elenco intero); `PUT /api/regni/{id}/mercato`
  `{voci?: [{verso, oggetto_id | categoria_id, nota?}], cambi?: [{moneta_id, in_moneta_id, tasso > 0}]}` (ognuno
  l'elenco intero; le monete dei cambi sono valute, D325, se no 422) → `RegnoDettaglio`.
- `GET /api/regni/pezzi` → `{forma_governo, tipo_possedimento, tipo_relazione, legge_successione, misura, piano: {id,
  nome, descrizione, archiviato, modificatori, emerge_da_id?, emerge_soglia?, portata?, flag?}[], facolta: {codice,
  descrizione}[] /* D322: il vocabolario delle facoltà di un seggio */}`;
  `POST /api/regni/pezzi` `{tipo, nome, descrizione?}` (201); `PATCH /api/regni/pezzi/{id}` `{nome?, descrizione?,
  archiviato?, emerge_da_id?, emerge_soglia? /* insieme */, portata?, flag? /* legge: rieleggibile,
  candidati_elettori */, modificatori?: [{misura_id, tipo: "somma"|"aumenta", valore}]}`.
- `POST /api/regni/{id}/relazioni` `{altro_id, tipo_id, pubblica?, nota?}` → `Relazione` (201, comincia adesso);
  `POST /api/regni/relazioni/{rid}/fine` (finisce adesso; 409 se già finita); `PATCH /api/regni/relazioni/{rid}`
  `{vista?, pubblica?, nota?}`; `DELETE` (scritta per sbaglio).
- `GET /api/regni/possedimenti?tipo=&id=&contenitore_id=` → `Possedimento[]`; `POST /api/regni/possedimenti`
  `{nome, tipo_id, descrizione?, contenitore_id?, titolare?: Chi, amministratore?: Chi, capitale?, portata?,
  misure?: {misura_id: valore}, posizione?: {piano_id, x, y}}` (201); `GET|PATCH|DELETE /api/regni/possedimenti/{pid}`
  (`PATCH` `{nome?, descrizione?, tipo_id?, contenitore_id?, amministratore?, capitale?, portata?, misure?}`: una misura
  null si toglie); `POST …/passaggio` `{titolare: Chi|null, motivo?}` (D293, D304; con la storia);
  `POST …/posizione` `{piano_id, x, y}` (D295: la posizione di adesso finisce, ne comincia una).
- `GET /api/regni/dominio?tipo=pg|npc|regno&id=` → `Dominio` (D292).
- `GET /api/regni/vassallaggi` → `Vassallaggio[]`; `POST /api/regni/vassallaggi` `{vassallo: Chi, signore: Chi, nota?}`
  (201; 409 se il vassallo ha già un signore, 422 se la catena torna su se stessa); `POST …/{vid}/rompi`; `DELETE …/{vid}`.
- `PATCH /api/regni/in-blocco` e `PATCH /api/regni/possedimenti/in-blocco` (D495), corpo `{ids: [int] (1–200), campi,
  nota?}`: gli stessi campi a più righe, con le regole della modifica di una sola. Campi ammessi: per i regni `accesso`,
  `motivo`, `archiviato`; per i possedimenti `tipo_id`, `contenitore_id`, `amministratore`. **Tutto o niente**: una riga
  rifiutata non ne cambia nessuna (la risposta dice «Nessuna riga è cambiata. Riga n di N: …», con il codice del
  rifiuto). Nella storia **un evento solo** (`genere: registrazione`, `dati.in_blocco = {cosa, ids, nomi, campi}`).
  → `{cambiati, evento_id, testo}` («3 regni: accesso Nascosto»). Solo il Master.
- Lo stesso per gli altri elenchi del Master (D495, `app/in_blocco.py`; tutto o niente, «Nessuna riga è cambiata.
  Riga n di N: …»): `PATCH /api/catalogo/in-blocco` `{ids (id delle voci, di qualunque tipo), campi: {archiviata:
  bool}}` → `{cambiati, nomi, testo}`, con le regole di ogni tipo (le statistiche e le risorse di sistema e il calendario
  principale non si archiviano); `PATCH /api/png/schede/in-blocco` `{ids, campi: {luogo?, possedimento_id?}}` (il luogo si
  scrive nella scheda, come salvandola) → `{cambiati, nomi, testo}`; `PATCH /api/organizzazioni/{oid}/membri/in-blocco`
  `{membri: [{tipo, id}], rango_id}` → l'organizzazione con `in_blocco = {cambiati, nomi, testo, evento_id}` e un
  evento nella sua storia. Il catalogo e l'archivio dei PNG non hanno una storia: nessun evento.
- `GET /api/regni/seggi` → `[{id, nome, regno_id, organizzazione}]`: i seggi di **ogni** organizzazione (regni,
  associazioni, casati, party), per i menu che scelgono un seggio (l'amministratore di un possedimento, gli elettori).
  Dal tavolo simulato del 07/12: il seggio del consiglio di un villaggio non compariva fra gli amministratori.
- `POST /api/regni/{id}/seggi` `{nome, descrizione?, titolo_id?, legge_id?, mandato_s?, ordine?, facolta?}` →
  `Seggio` (201; `facolta`: codici del vocabolario, D322, una facoltà sconosciuta è un 422; vuoto = nessuna);
  `PATCH /api/regni/seggi/{sid}` (anche `facolta`, l'elenco intero) → `{seggio, note}` (cambiando il titolo, chi
  siede perde il vecchio e riceve il nuovo);
  `DELETE` → `{note}`; `PUT …/elettori` `[{tipo: "seggio"|"gruppo", id}]` → `Seggio`; `GET …/successione` →
  `Successione`; `POST …/insedia` `{occupante: Chi (pg, npc) | null, motivo?}` → `{seggio, note}` (D301: il titolo passa,
  il mandato riparte, la storia registra).
- Gli inneschi di un regno (azione `avviso`) e il contratto di un vassallaggio (azione `dovuto`) si creano, cambiano,
  tolgono e registrano con `/api/inneschi` (D358, sotto); `/api/regni/inneschi` non c'è più.
- `GET /api/regni/avvisi` → `Avviso[]`; `GET /api/regni/storia?regno_id=&possedimento_id=&seggio_id=` → `Evento[]`.

## Novità per il giocatore (`/api/novita`, D497, revisione 0116)

Ciò che è cambiato in un suo PG dall'ultima volta che il giocatore ha guardato: la differenza fra l'istantanea di ciò
che ha visto (scheda e missioni come le riceve lui) e ciò che vede adesso. Nessun gesto scrive una novità.

- `GET /api/novita?pg_id=&assorbi=` → `{novita: Novita[], non_lette, nuove: number[]}`: confronta, scrive le novità e
  rinnova l'istantanea; le ultime 50, dalla più recente; `nuove` = gli id scritti da questa lettura. La prima volta fa
  solo l'istantanea. `assorbi=true` rinnova senza scrivere (dopo un gesto del giocatore). Un PG di chi chiede (il
  Master: ognuno, con la sua istantanea), altrimenti 404.
- `POST /api/novita/lette` `{pg_id, fino_a?}` → `{non_lette}`: segna lette (fino a quell'id).
- `Novita` = `{id, pg_id, sezione, ref, testo, letta, at, ora_gioco}`: `sezione` fra `livello`, `exp`, `cittadinanza`, `oggetti`,
  `status`, `abilita`, `titoli`, `talenti`, `classi`, `devozioni`, `maledizioni`, `famigli`, `reputazione`, `missioni`,
  `partecipazioni`, `obiettivi` (D504: «x di y» per partecipazione, solo i cambi), `organizzazioni` (D504: le
  organizzazioni del PG con il rango); `ref` = l'id della voce nella sezione (`=` per un valore solo); `testo` con i
  nomi di allora; il cambio dell'EXP dice da dove viene, dalle righe di ricompensa («(+11% dallo scontro «X», +20% dal
  Master)»). `at` = l'ora vera; `ora_gioco` (D504, revisione 0120) = l'ora del mondo, il presente del PG (null per
  quelle di prima).

## Avvisi per le combinazioni (`/api/avvisi-combinazione`, D490, revisione 0113)

Tutto passa da `app/avvisi_combinazione.py`. Un avviso lega una classe e un regno per id (ciascuno dei due può
mancare, «qualunque», non entrambi) a un testo del Master che chi crea un PG legge prima di confermare: non vieta
nulla. Le rotte del Master sono anche il contratto per il modello linguistico che verrà (D14, D490). Errori: 404 se
l'avviso, la classe o il regno non c'è, 422 per dati non validi, 403 al giocatore sulle rotte del Master.

```ts
AvvisoCombinazione = {id; classe: {id, nome, archiviato}|null /* qualunque */; regno: {id, nome, archiviato}|null;
                      testo}
```

Per ogni utente:
- `GET /api/avvisi-combinazione/creazione?classe_id=&regno_id=` → `AvvisoCombinazione[]` (per id): gli avvisi le cui
  voci indicate coincidono tutte con quelle scelte; una voce non indicata nella richiesta (non ancora scelta) non
  coincide con nessuna. Un id che non c'è non coincide con nulla (nessun errore); al giocatore un regno nascosto
  (D489) vale come non scelto.

Solo il Master:
- `GET /api/avvisi-combinazione?classe_id=&regno_id=` → `{avvisi: AvvisoCombinazione[], classi: {id, nome,
  scelta_creazione}[], regni: {id, nome, accesso}[]}`: gli avvisi (filtrabili per la voce che indicano) e le classi e
  i regni non archiviati fra cui sceglierne le voci.
- `POST /api/avvisi-combinazione` `{classe_id?, regno_id?, testo (1–1000)}` → `AvvisoCombinazione` (201; senza
  nessuno dei due id 422).
- `PATCH /api/avvisi-combinazione/{id}` `{classe_id?, regno_id?, testo?}` (i campi inviati; un id null = qualunque,
  ma non entrambi) → `AvvisoCombinazione`.
- `DELETE /api/avvisi-combinazione/{id}` → 204.

Eliminata la classe o il regno, i suoi avvisi spariscono (CASCADE); archiviati, restano e non contano per chi non può
più sceglierli.

## Inneschi (`/api/inneschi`, D302, D335, D358, revisione 0075)

Un innesco solo per tutti i sistemi, solo Master. Quando scatta (`prossima_ora` sull'orologio della campagna), ogni
quanto (`ogni_s`, vuota = una volta), attivo o fermo, chi lo possiede per id e l'effetto: un'**azione verso
un'entità per id**. Scattato è un avviso (calcolato in lettura) finché il Master non lo registra. Le azioni di oggi:

| azione | di chi | dati | registrata |
|---|---|---|---|
| `avviso` | organizzazione, vassallaggio, PG | — | va nella storia dei regni (se non è di un PG) |
| `dovuto` | vassallaggio | `misura_id`, `percentuale` \| `quantita` | storia dei regni; `dovuto` nella risposta, nessun trasferimento |
| `reputazione` | PG | `bersaglio {tipo: npc\|dio\|organizzazione, id}`, `delta` ≠ 0 | la reputazione cambia di `delta` per scatto; `riga` |

```
Innesco = {id; azione; proprietario: {tipo: "organizzazione"|"vassallaggio"|"pg"|"mondo", id|null, nome}; regno_id|null;
           vassallaggio_id|null; pg: {id, nome}|null; testo; prossima_ora; calendario; ogni_s|null; attivo;
           scattato: int; secondi_rimasti|null; missione: {id, titolo}|null; bersaglio: {tipo, id, nome}|null;
           delta|null; misura: {id, nome}|null; percentuale|null; quantita|null; durata_s|null; pubblico; avvisa;
           dovuto: {misura_id, misura, per_volta, scatti, totale, dominio_del_vassallo|null, percentuale, quantita,
                    vassallo: Entita, signore: Entita}|null}
```

- `GET /api/inneschi?azione=&organizzazione_id=&vassallaggio_id=&pg_id=` → `{ora_gioco, azioni: string[], inneschi:
  Innesco[], avvisi: (Innesco & {avviso: string})[]}`: le viste filtrano (la reputazione chiede
  `azione=reputazione`). Un innesco fermo, che non avvisa o di un'organizzazione archiviata non scatta (`scattato` 0).
- `POST /api/inneschi` `{azione, proprietario: {tipo, id?}, testo?, prossima_ora? | tra_s?, ogni_s?, missione_id?,
  pubblico?, avvisa?, e i dati dell'azione}` → `Innesco` (201). Senza `prossima_ora` né `tra_s` scatta alla prima
  ricorrenza da adesso. D383: l'azione `evento` (dati: `durata_s`) è anche del mondo (`{tipo: "mondo"}`, senza id);
  `avvisa` assente = come vuole l'azione (un evento non avvisa, le altre sì); `pubblico` lo sanno tutti. 422
  per un'azione sconosciuta, un proprietario che l'azione non ammette, un dato che l'azione non usa o che manca; 404
  per un proprietario, un bersaglio o una missione che non c'è; 409 per un vassallaggio rotto.
- `PATCH /api/inneschi/{id}` (i campi inviati, anche `null`; più `attivo`) → `Innesco`; l'azione e il proprietario
  non cambiano. `DELETE /api/inneschi/{id}` (204).
- `POST /api/inneschi/{id}/registra` `{nota?}` → `{innesco, scatti, …l'esito dell'azione}` (`dovuto` per un contratto,
  `riga` per la reputazione); 409 se non è ancora scattato o non avvisa. La prossima ora va oltre adesso; un innesco che non ricorre
  si ferma.
- D385 (revisione 0089): un `evento` ha anche `concessioni: Concessione[]` (ciò che concede mentre dura, sempre
  vincolato) e `dura: boolean` (se dura adesso). `PUT /api/inneschi/{id}/concessioni` `{concessioni?: RigaConcessione[],
  bonus?: BonusIn[]}` (Master) → `{innesco, note}`: sostituisce ciò che concede, con le stesse regole delle missioni.
  Valgono mentre dura, per chi dice il proprietario: del mondo tutti i PG e i PNG, di un'organizzazione i membri (non
  archiviata), di un PG lui. 422 se non è un evento o per una concessione non vincolata. D386 (revisione 0090): del
  mondo anche gli esemplari vivi; di un'organizzazione o di un PG anche i pet con il padrone, se lui ha una passiva con
  il comportamento `estende_ai_pet`.
- Gli avvisi dei regni (`GET /api/regni/avvisi`, tipo `innesco`) vengono da qui: gli inneschi che non sono di un PG.
  Il dettaglio di un regno (`inneschi`) e il contratto di un vassallaggio (`contratto`) sono `Innesco[]` filtrati.
  `/api/regni/inneschi` e `/api/reputazione/inneschi` non ci sono più.

## Famigli (`/api/famigli`, D344–D350, revisione 0074)

Un pet (famiglio, cavalcatura, evocazione) è un esemplare di una specie del bestiario (`creatura_istanza`) legato al
PG dallo status «Legame permanente» (perenne, addosso all'esemplare, `usata_da_pg_id` = il padrone). Statistiche e
risorse vengono dalla specie al suo livello (D345), le abilità dalla specie e sue (D346).

```
Famigli = {controllo: number; in_campo: number; legati: int; esemplari: Esemplare[]}   // in_campo: D375
Esemplare = {id; nome; nome_proprio: string|null;
  specie: {id; nome; rarita: string|null; rarita_nome; cavalcabile: bool; livello_riferimento: int; abbozzo: bool};
  livello: int; exp_pct: number; viva: bool; descrizione: string;
  statistiche: {statistica_id; codice; nome; base; crescita; valore}[];      // valore = al livello dell'esemplare
  risorse: {codice; nome; colore; valore: number|null; massimo: number|null}[]; // dalle formule di tutti
  abilita: {id: int|null; abilita_id; nome; tipo; descrizione; grado; pct; x; da: "specie"|"concessa"|"sua"; fonte?: string}[];  // D386: concessa da una fonte (un evento)
                                 // D400: una riga «specie» porta l'id dell'istanza dell'esemplare che la rappresenta
  legame_id: int;                                                            // l'istanza di «Legame permanente»
  maledizioni: Maledizione[]}                                                // D362: come `Character.maledizioni` (le nascoste solo al Master)
```

- `GET /api/famigli/pg/{char_id}` → `Famigli` (il giocatore solo i suoi PG; è anche `famigli` della scheda).
  `controllo` = la derivata `controllo` della scheda (`base + ⌊Autorità / divisore⌋`, di partenza 1 e 50, con i
  modificatori sul valore e sui parametri `base` e `divisore`, D350, D364, revisione 0076).
- `PATCH /api/famigli/pg/{char_id}/{esemplare_id}` `{nome}` anche il giocatore, per i pet del suo PG (D366): solo
  `nome` (null = torna quello della specie); un altro campo, o un esemplare che non è legato al suo PG → 403; un PG non
  suo → 404. La risposta è `Famigli` più `id`.
- Solo Master; ogni risposta è `Famigli` più `id` (dell'esemplare o dell'istanza d'abilità):
  - `POST /api/famigli/pg/{char_id}` `{specie_id, nome?, livello?, descrizione?, oltre_il_limite?}` → 201: lega un
    esemplare nuovo (livello vuoto = quello di base della specie, o 1). Oltre il controllo è un 422, salvo
    `oltre_il_limite: true`. Specie archiviata o sconosciuta: 422.
  - `PATCH /api/famigli/pg/{char_id}/{esemplare_id}` `{nome?, descrizione?, livello?, exp_pct? (0–<100), viva?}`: la
    rettifica (D347). Livello, esperienza e `viva` non si svuotano (422). `viva: true` riporta in vita un pet morto
    (resta legato, D375), con 1 HP se ne aveva 0; `false` lo fa morire.
  - `POST …/{esemplare_id}/exp` `{pct (> 0)}` → anche `esito: {livello, exp_pct, saliti}`: ogni 100% un livello; D452: l'avanzo resta (ricontestualizzato) e salendo le risorse tornano piene.
  - `DELETE /api/famigli/pg/{char_id}/{esemplare_id}`: scioglie il legame; l'esemplare resta.
  - `POST …/{esemplare_id}/abilita` `{abilita_id, grado? (1), pct? (0)}` → 201; `PATCH …/abilita/{istanza_id}`
    `{grado?, pct?}`; `DELETE …/abilita/{istanza_id}`: le abilità sue (D346). Quelle della specie si cambiano nel
    bestiario.
  - Un esemplare che non è legato a quel PG: 422.

### I pet in campo (D348, D375, D376)

- `in_campo` = la derivata `pet_in_campo` della scheda: quanti pet il PG può avere in campo insieme (di base 1; i
  modificatori sul valore o su `base`).
- Lo scontro (`Battle`) ha `pet: {[id del padrone nello stato]: {limite, in_campo, pet: [{id, nome, livello, viva,
  cid: string|null, in_campo: bool}]}}`: i pet dei PG di chi legge (il Master: di tutti); `in_campo` conta i vivi. Un
  pet in campo è un combattente `f<id dell'esemplare>` con `padrone` (l'id del padrone nello stato) e `creatura_id`; lo
  comanda il giocatore del padrone (è fra i suoi `mine`) e chi guarda con il padrone lo vede intero.
- `POST /api/scontri/{sid}/pet/chiama` `{version, padrone, esemplare_id, oltre?}`: chiama in campo un pet legato al
  PG `padrone`. Il giocatore solo per un suo PG (403) e nel turno di lui (409); costa l'azione bonus (422 se è già
  usata); al più `limite` pet vivi in campo (409). Il pet entra nell'ordine subito dopo il padrone. Un pet morto: 409.
  Il Master può sempre: fuori dal turno del padrone senza costo, nel suo turno senza costo se l'azione bonus è già
  usata, oltre il limite con `oltre: true`. Un pet ritirato torna con ciò che ha.
- `POST /api/scontri/{sid}/pet/ritira` `{version, padrone, cid}`: lo ritira, alle stesse condizioni; esce come con
  `…/esce` (resta nello stato, `uscito`) e si può richiamare.
- Un pet affidato a una stalla non compare in `pet` e chiamarlo dà 409.

### Le stalle (D375, D376)

- `famigli` ha `legati` (i pet con il PG: contano nel controllo) e `affidati` (quelli in una stalla); ogni esemplare
  ha `stalla: {id, nome} | null`.
- `GET /api/famigli/stalle` → `{stalle: [{id, nome, posti, occupati, liberi}]}`: i possedimenti con la misura
  «Posti per pet» (flag `posti_pet`) > 0, per nome. Chiunque è autenticato.
- `POST /api/famigli/pg/{char_id}/{esemplare_id}/affida` `{stalla_id}`: il pet va nella stalla (o ci si sposta da
  un'altra). Non una stalla o piena: 422; il pet in campo nello scontro in corso: 409.
- `POST /api/famigli/pg/{char_id}/{esemplare_id}/reclama` `{oltre_il_limite?}`: torna con il PG; con il controllo
  pieno 422, salvo il Master con `oltre_il_limite: true` (il giocatore: 403).
- Il giocatore solo per i pet del suo PG (un PG o un pet non suo: 404); il Master per tutti. Rispondono come il `GET`
  dei famigli. Nessun costo, per ora.

### Il legame (D375, D377)

- Ogni esemplare ha `legame: {valore, massimo, soglia?, conta?} | null`: il Master lo riceve sempre, con `soglia` e
  `conta` (se conta nel controllo); il giocatore solo se la visione gli dà il campo `legame` esatto (senza soglia),
  altrimenti `null`. La risorsa del legame non è fra le `risorse` dell'esemplare.
- `legati` conta i pet nel controllo: con il PG e con il legame non sopra la soglia.
- `PATCH /api/famigli/pg/{char_id}/{esemplare_id}` `{legame}`: solo il Master, da 0 al massimo (422 fuori; il
  giocatore 403).
- La visione ha il campo `legame` (`PUT /api/visione`, percepire e celare): partenza nulla; non lo danno esserne
  parte, i compagni, Analisi.
- Nello scontro la voce della risorsa porta `vista: "legame"` e manca per chi non vede quel campo esatto.

### Le abilità di comando (D351, D378)

- La meccanica ammette `bersaglio.lato: "pet"` («I propri pet»; `vocab.sides`). In scontro (`/azione`,
  `/anteprima`) i bersagli validi sono i pet in campo di chi agisce (`padrone`) e, con una passiva con il
  comportamento `comanda_evocazioni`, le sue evocazioni. Senza pet: 422 «… non ha pet da comandare.»; con più pet e
  un effetto singolo senza scelta: 422.
- Nel gesto (`POST /api/gesto`) di un PG i suoi pet con lui (non affidati) entrano da soli: `bersagli` può restare
  vuoto.

## D357, D360: la Forgia chiede solo il nome, l'elenco «Da completare» (scelte 4700–4708)

- `POST /api/forge/preview` e `POST /api/forge/entries` per `classes`, `races`, `titles`: basta `{name}`. I campi che
  diventano concessioni, per id:
  - classe: `abId` (l'abilità iniziale), `equip: [{oggetto_id, qty?}]` (oggetti, consegnati una volta con la quantità);
    `ctype: "base"` = la classe si sceglie alla creazione (`scelta_creazione`);
  - razza: `traitIds: int[]` (talenti razziali), `langIds: int[]` (lingue);
  - titolo: `abId` (l'abilità che concede).
  Un id che non è un'abilità o un oggetto del catalogo → 422 («Catalogo delle classi: …») e nulla nasce. Gli altri
  campi (e il testo delle bozze di prima: `ab`, `equip[].name`, `traits`, `langs`, `effText`) vanno nella descrizione.
- `GET /api/forge/meta` → anche `concedibili: {abilita: [{id, nome, tipo, x, archiviata, lingua: bool}], oggetti:
  [{id, nome, archiviata}], lingua: int|null}` (`lingua` = la categoria «Lingua» delle skill).
- `GET /api/catalogo/da-completare` (solo Master; il giocatore 403) → `{righe: RigaDaCompletare[]}`:

```
RigaDaCompletare = {tipo: string;        // voce.tipo («classe», «creatura», «abilita»…), oppure «esemplare»
  tipo_nome: string;                      // come lo legge il Master («Classe», «Specie», «Maledizione», «Esemplare»…)
  sottotipo: string|null;                 // il tipo di un'abilità
  id: int; nome: string;
  motivo: string;                         // «Abbozzo: …», oppure le righe «Bonus:/Malus:» o «Passiva:» ancora testo
  pg_id: int|null}                        // solo un esemplare: il PG a cui è legato
```

  Abbozzi di ogni tipo (`stato = 'abbozzo'`, non archiviati), poi le maledizioni con una riga «Bonus:» o «Malus:» in
  descrizione e senza modificatori né concessioni, poi gli esemplari con una riga «Passiva:» e senza abilità passive
  sue.

## Gli status nelle meccaniche per id, lo status abbozzo (D356, revisione 0077)

- In una meccanica uno status si indica **per id**: `voce:<id>` nei campi `status` (azione «rimuovi» e «consuma»,
  condizione, scaling, costo in stack) e `consuma_status` (combo), l'id intero in `azione.applicazione.status_id`.
  Le API lo accettano così; accettano ancora il nome (o un altro nome), che diventa l'id al salvataggio. Un nome che
  non è nel catalogo: 422, come prima.
- `mech_nomi` (catalogo delle abilità, abilità della scheda, particolarità, contesto delle richieste) lascia gli status
  per id; le altre entità restano tradotte in nomi. `mech_testo` dice il nome.
- `GET /api/forge/meta` (e `GET /api/incanti/meta`) → `mech.status.status` è indicizzato per id (la chiave è l'id
  come testo): `{"<id>": {id, nome, alias?, abbozzo?, polarita, desc, mod, stack_max?, soglia?, diventa?, tipo?,
  negativo?}}`. `mech.templates[*].mech` (e `.miracolo.mech`) hanno gli status per id; un nome che il catalogo non ha
  resta testo.
- `POST /api/status` accetta `abbozzo: true` (solo Master, solo alla creazione): lo status nasce abbozzo (D6), con
  i campi che il corpo porta (dall'editor delle meccaniche: nome e polarità). `GET /api/status` → `status[*].abbozzo`.
  Qualunque `PATCH /api/status/{id}` lo rende definito; `abbozzo` nel corpo di `PATCH` si ignora.

## Le etichette sono voci del catalogo, l'editor delle meccaniche per id (D368, revisione 0078)

- Un'**etichetta** è una voce del catalogo (`voce.tipo = "etichetta"`): nome, altri nomi, descrizione, stato.
  - D535: `GET /api/catalogo/elenchi` → `{tipi, voci: [{id, tipo, nome, descrizione, abbozzo, archiviata}]}`, gli
    elenchi del mondo nel loro ordine; `POST` `{tipo, nome, descrizione?}` → 201, `PATCH /api/catalogo/elenchi/{id}`
    `{nome?, descrizione?, archiviata?, sposta?: -1 | 1}`. Solo Master.
  - `GET /api/catalogo/etichette` → `{etichette: [{id, nome, alias, descrizione, stato, abbozzo, archiviata}]}`
    (archiviate comprese).
  - `POST /api/catalogo/etichette` `{nome, descrizione?, alias?, abbozzo?}` → 201 `{id, etichette}`. `abbozzo: true`
    (solo alla creazione) la fa nascere da completare (D6). Nome già usato: 422.
  - `PATCH /api/catalogo/etichette/{id}` `{nome?, descrizione?, alias?}` → `{id, etichette}`. Rinominata, il nome di
    prima diventa un altro nome; qualunque modifica la rende definita.
  - D477 (revisione 0109): `GET /api/catalogo/etichette/portate/{voce_id}` → `{voce_id, etichette: [id]}`, le
    etichette che una voce porta (una specie, una razza, uno status); `PUT` stesso percorso `{etichette_ids: [id]}` →
    lo stesso, al posto di prima (un'etichetta che non c'è → 404).
  - `POST /api/catalogo/etichette/{id}/archivia` e `/ripristina`. Solo Master: un giocatore riceve 403; un id che
    non c'è: 404.
- In una meccanica un'etichetta si indica **per id**: `voce:<id>` in `etichette` e in `rider[].etichetta`;
  `#voce:<id>` dove è citata (`trigger.abilita` con l'evento `dopo_abilita`, `interazioni[].dopo`, `fusione`). Le API
  accettano ancora il nome: si cerca fra le sfere, gli dei e le etichette (nome o altro nome); un nome che non c'è fa
  nascere l'etichetta **abbozzo**. Un `voce:<id>` che non è un'etichetta, una sfera o un dio: 422.
- `mech_nomi` (catalogo delle abilità, abilità della scheda, particolarità, contesto delle richieste) è ora **tutto
  per id**, come la meccanica salvata: è la forma che l'editor legge e rimanda. `mech_testo` dice i nomi.
- `GET /api/forge/meta` (e `GET /api/incanti/meta`) → `mech.voci`: per ogni tipo (`tipi_danno`, `statistiche`,
  `stat_combattimento`, `sfere`, `risorse`, `abilita`, `specie`, `etichette`) una mappa `{riferimento: {nome, alias?,
  gruppo?, abbozzo?, desc?}}`. Le etichette comprendono le sfere (gruppo «Sfere») e gli dei (gruppo «Dei»).
- `POST /api/catalogo/creature` accetta `abbozzo: true` (la specie evocata creata al volo dall'editor).
- Lo scontro (`catalogo_status.etichette`) porta `{nome o altro nome in forma di confronto: id}`: il motore riconosce
  per id l'«Arma» che l'attacco base scrive per nome.

## La visione (`/api/visione`, D354, D371, revisione 0081; solo Master)

Chi vede che cosa, con che grado, perché (app/visione.py). Passo 1: le visioni scritte e la spiegazione; nessuna
uscita del server le usa ancora (lo scontro e il gesto dal passo 2). Gradi: 0 `nulla`, 1 `esiste` (il nome), 2
`minimo` (la fascia, lo stato a parole), 3 `esatto` (il valore), 4 `intero` (tutto).

- `Chi = {tipo: pg|npc|creatura|organizzazione, id}` (i membri di un'organizzazione ne ereditano le visioni);
  `Cosa = {tipo: pg|npc|creatura|status, id}`; `campo`: `""` (il portatore in sé) o `vita`, `risorse`,
  `statistiche`, `livello`, `difese`, `status`, `abilita` (di uno status solo `""`).
- `GET /api/visione?tipo=&id=` → `{visioni: [Visione], gradi, campi}`: tutte, o solo le righe di un osservatore
  (non quelle ereditate). `Visione = {id, osservatore: {tipo, id, nome}, dato: {tipo, id, nome}, campo, grado,
  nome_grado, nota, dal, al, vale, at}`: dalla 0147 (D592) una riga è un permesso del Master, da `dal` ad `al` (null =
  finché non lo toglie); `vale` = se vale adesso, al presente di chi guarda.
- `PUT /api/visione` `{osservatore: Chi, dato: Cosa, campo?, grado, nota?, dal?}` → `Visione`. Il permesso vince su
  ogni altra fonte, anche se abbassa. Senza `dal`, da adesso. Un grado nuovo chiude il permesso di prima e ne apre un
  altro; nello stesso momento lo cambia. Ciò che si sa da un altro è un ricordo (D591), non una riga di qui.
  Campo sconosciuto, grado fuori scala, un campo su uno status → 422; chi o cosa che non c'è → 404.
- `DELETE /api/visione/{id}` → 204 (404 se non c'è): da adesso non vale più e resta fra i finiti; uno già finito, o mai
  cominciato, sparisce.
- `POST /api/visione/spiega` `{osservatore: Chi, dato: Cosa, campo?}` → `{osservatore, dato, campo, grado,
  nome_grado, fonti: [{fonte: master|parte|compagno|partenza, grado, nome_grado, perche, riga_id}]}`, la fonte
  che vale per prima. Senza riga del Master: sé stesso e il proprio famiglio interi, un compagno di gruppo vita e
  risorse esatte, il grado di partenza (regole `visione_partenza_<campo>`). Di uno status senza
  riga: esatto se visibile, nulla se nascosto (D53).

### La visione nello scontro e nel gesto (D354, passo 2)

- **Scontro**: `GET /api/scontri/attivo?come=<id del combattente>` e le rotte che rispondono con lo scontro
  (azione, reazione, fine turno, mantenuti; `?come=` dove non c'è un `attore`) danno a un giocatore ciò che vede il
  suo PG `come` (altrimenti il primo nello scontro); la risposta porta `come`. Di ogni combattente che non controlla:
  `hp`, `hp_max`, `mp`, `mp_max`, `sp`, `sp_max`, `arma`, `iniziativa` possono essere `null`, `stato_vita` (Illeso,
  Ferito, Gravemente ferito, Inerme) c'è quando ne vede la vita al minimo, `stat`, `resistenze`, `status`, `abilita`,
  `cooldown`, `mantenuti` possono essere vuoti; `vista` = {campo: grado}. Il Master riceve tutto, senza `vista`.
- Il registro (`state.registro`, `result.eventi`) e i passi (`result.passi`) sono già scritti per chi legge: la vita
  di chi non vede esatto diventa a parole o sparisce, i valori del bersaglio nei passi diventano testo senza numeri.
  `POST /api/scontri/{id}/anteprima`: anche `richieste[].soglia` è `null` (e l'etichetta senza «≤ n») quando la
  soglia dice un valore del bersaglio che chi agisce non vede.
- **Gesto**: `GET /api/gesto/entita?come=<id del PG>`: ogni voce che non è un PG del giocatore porta `vista`
  ({entita, livello, vita}), `livello`/`hp`/`hp_max` `null` e `fascia`/`stato_vita` secondo i gradi, `sotto` vuoto se
  non vede il portatore esatto; una voce di grado nulla non c'è. La stima (`POST /api/gesto` modo stima) ha
  `colpire` `null` e `lanci` `null` quando non si vede la difesa o la vita del bersaglio.

### Percepire, celare, Analisi (D354 passo 3, D372)

- **Abilità**: i comportamenti `percepire` e `celare` chiedono il dato `{"campo": "<campo della visione>", "grado": 0–4}`
  (una lista, un campo una volta sola; `""` = ogni campo). `GET /api/abilita` porta `dati_richiesti.percepire` =
  `dati_richiesti.celare` = `"visione"`, `campi_visione` [{v, nome}] e `gradi_visione` [{v, nome}]; nella risposta
  gli elementi hanno `nome` («vita · esatto»).
- **Derivate**: `lettura` (10 + INT/10) e `furtivita` (10 + DEX/10), come ogni derivata della scheda.
- **`POST /api/visione/spiega`**: fra le fonti anche `rivelato` (chi guarda ha applicato uno status «rivelato»: intero)
  e `percepire` (con lettura e furtività nel perché); la `partenza` può essere abbassata da celare.
- **Scontro**: dopo un effetto `rivela` chi l'ha usato vede intero il bersaglio; il registro degli altri dice
  «‹chi› analizza ‹bersaglio›.».

### Legami, missioni, regni nella visione (D354 passo 4, D373)

- **`PUT /api/visione`**: il `dato` può essere anche `legame`, `segreto`, `missione`, `obiettivo`, `finale`,
  `relazione` (fra regni): `campo` vuoto, `grado` 0, 1 (sa solo che c'è, D596) o 3 (altrimenti 422). Un `luogo` (D595) ha i
  campi `""`, `dove`, `governo`, `numeri`, ognuno con il suo grado da 0 a 4: `""` non vale per gli altri. Un'organizzazione come osservatore
  vale per i suoi membri. `POST /api/visione/spiega` dice il perché (`master`, `parte`, `partenza`).
- **Legami e segreti**: le rotte di sempre (`visibilita`/`visibile_a`, `rivelato_a`, `…/rivela`, `…/nascondi`)
  scrivono righe di visione sui PG; nelle risposte del Master `visibile_a` e `rivelato_a` sono i PG con una riga.
- **Missioni**: `PUT /api/missioni/conoscenza` scrive o toglie una riga; `GET /api/missioni/{id}` accetta `?pg_id=`.
  Senza `pg_id` il giocatore guarda con il suo primo PG (niente unione, D371).
- **Regni**: `GET /api/regni/pubblici` e `GET /api/regni/pubblici/{id}` accettano `?pg_id=` (un PG di chi chiede; il
  Master: ognuno; altrimenti 404). Le relazioni sono quelle che quel PG conosce: pubbliche o rivelate, non negate.
  Senza `pg_id` il giocatore guarda con il suo primo PG, il Master vede solo le pubbliche.

### Il regno nascosto nella visione (D489, revisione 0114)

- **`PUT /api/visione`**: il `dato` può essere anche `regno` (`{tipo: "regno", id}`: il regno in sé, l'id della sua
  voce): narrativo, sì/no, `campo` vuoto, grado 0 o 3 (altrimenti 422); `fonte` `master` (rivela o nega: vince su
  tutto, anche su chi ne è parte) o `altri` (con `da`). Un'organizzazione come osservatore vale per i suoi membri.
  `DELETE /api/visione/{id}` toglie la riga. È il contratto per il modello linguistico (D490): rivelare un regno
  nascosto a un PG è `PUT /api/visione {osservatore: {tipo: "pg", id}, dato: {tipo: "regno", id}, grado: 3}`,
  negarlo lo stesso con `grado: 0`.
- **`GET /api/visione/scelte`**: fra i `dati` i regni nascosti (`tipo: "regno"`); degli altri lo sanno tutti.
- **`POST /api/visione/spiega`**: di un regno non nascosto la fonte è `partenza` (esatto, lo sanno tutti); di uno
  nascosto `parte` (esatto) per il PG che ne è cittadino, ne è partito (il suo regno di partenza), membro, ha un possedimento dentro uno del regno, ne è
  vassallo (anche lungo la catena) o siede in un suo seggio, e per l'organizzazione stessa; altrimenti `partenza`
  nulla, o `master`, o `altri`.
- **Le uscite per il giocatore** (e per il Master che guarda con un PG): un regno nascosto che chi guarda non conosce
  è `{…, id: null, nome: "????", nascosto: true}` dove un oggetto lo indicava (id e nome), e «????» dentro i testi.
  Valgono `GET /api/regni/pubblici`, `GET /api/regni/pubblici/{id}` (404), `GET /api/regni/pg/{id}`,
  `GET /api/characters` e `GET /api/characters/{id}` (cittadinanza, partenza, reputazione, ogni testo),
  `GET /api/reputazione/pg/{id}`, `GET /api/organizzazioni/pg/{id}`, `GET /api/calendario` (entità, testi e ciò che
  una voce cambia; prima del filtro `entita`, che quindi non trova un regno sconosciuto), `GET /api/missioni` e
  `GET /api/missioni/{id}`. `GET /api/regni/partenza` resta come in D489 (il posto «????» con `nome: null`). Un regno
  aperto, consigliato o chiuso non cambia: lo sanno tutti.

### I fatti nel tempo nella visione (D382, revisione 0087)

- **`PUT /api/visione`**: il `dato` può essere anche `innesco`, `seggio` (il mandato), `vassallaggio`, `evento_regno`
  (la storia dei regni), `evento_reputazione` o `posizione` (di un possedimento): narrativo, sì/no come sopra. Sono in
  `GET /api/visione/scelte`.
- **La partenza** (`POST /api/visione/spiega`, fonte `parte`): un PG sa i suoi inneschi e i contratti dei suoi
  vassallaggi, il seggio in cui siede, i suoi vassallaggi, le posizioni dei suoi possedimenti, la storia che tocca
  lui, i suoi possedimenti, il suo seggio o un suo innesco, i cambi della sua reputazione. Il resto è nulla finché il
  Master non lo rivela.

### L'interfaccia del Master sulla visione (D354 passo 5, D374)

- **`GET /api/visione/scelte`** (solo il Master): `{osservatori: [{tipo, id, nome}], dati: [{tipo, id, nome}], ora}`, per
  scegliere chi guarda e che cosa nella pagina «Visione» e nella finestra «Rivela a…».
- **`GET /api/visione?dato_tipo=&dato_id=`**: solo le righe su quel dato.
- **`GET /api/scontri/attivo?guarda_pg=`** (solo il Master): lo scontro come lo vede quel PG; `guarda_come: {id, nome}`
  nella risposta, `master` resta vero. Il giocatore che lo passa non ottiene nulla di diverso.
- **`GET /api/gesto/entita?come=`** per il Master: i bersagli come li vede quel PG; chi agisce resta chiunque.

## Il testo dell'oggetto a parti (D507, revisione 0122; solo Master)

- `GET /api/catalogo/oggetti/{id}/parti` → `{oggetto_id, descrizione, parti: [{id, ordine, testo, modo, abilita_id,
  abilita_nome, grado_min, condizione}]}`. `modo` = `aggiunge` (si aggiunge al testo letto fin lì) o `sostituisce`
  (lo sostituisce). `abilita_id` vuoto = la parte si legge solo per rivelazione; `grado_min` vuoto = 1. Oggetto che
  non c'è → 404.
- `PUT /api/catalogo/oggetti/{id}/parti` `{parti: [{id?, testo, modo = "aggiunge", abilita_id?, grado_min?}]}` (al
  più 50; testo 1–4000 caratteri; `grado_min` 1–99 e solo con un'abilità) → come il GET. Scrive tutte le parti
  nell'ordine dell'elenco: una riga con `id` cambia quella parte e ne tiene le rivelazioni, una senza ne crea una,
  una parte assente si toglie con le sue rivelazioni. Abilità che non c'è, `id` che non è di quest'oggetto, testo
  vuoto, modo sconosciuto → 422.
- **Rivelare una parte** è una riga della visione: `PUT /api/visione` con `dato: {tipo: "parte", id}` (narrativo:
  grado 0 o 3, senza campo). Chi ha l'abilità della parte al grado minimo la legge già (fonte «parte»); una riga del
  Master a 0 la nega anche a lui. La rivelazione è dell'osservatore (il PG), non della copia. `GET /api/visione/scelte`
  elenca anche le parti («Lettera», parte 2).
- **Le copie** (`oggetti` della scheda del PG, `GET /api/oggetti/{tipo}/{id}` e le risposte che le ripetono):
  `descrizione` = il testo che il portatore legge adesso (la descrizione della voce, poi in ordine ogni parte letta,
  che si aggiunge con una riga vuota o sostituisce il testo fin lì). Solo al Master: `parti: [{…come sopra, letta:
  bool, perche}]`, tutte, con se il portatore la legge e perché. Il giocatore non riceve `parti`.

## Le persone dopo il tavolo (D508, revisione 0125; solo Master salvo dove detto)

- **Dove si trova** (separato da «Vive a», `possedimento_id`): `PUT /api/png/schede/{id}/si-trova` `{possedimento_id:
  int | null}` → `{npc, note}` (D515: le consegne del luogo). PNG o possedimento che non c'è → 404. `Npc.si_trova = {id, nome} | null`.
- **La sorte** è uno status del catalogo: «In custodia», «In arresto», «Fuggito» (neutri, perenni, senza flag), dati e
  tolti a un PNG con le rotte di sempre (`POST /api/status/portatori/npc/{id}`, `DELETE /api/status/istanze/{id}`).
- **Gli altri nomi:** `POST /api/png/schede/{id}/alias` `{nome}` → 201 `{npc, alias: {id, nome}}` (nome uguale al
  principale o già presente → 422); `DELETE /api/png/alias/{alias_id}` → `{npc}`. `Npc.alias = [{id, nome}]` (Master).
  Un nome parte nascosto ai giocatori e si rivela con la visione: `PUT /api/visione` con `dato: {tipo: "alias", id}`
  (narrativo, grado 0 o 3, senza campo); `GET /api/visione/scelte` elenca gli alias («Merrow, altro nome di Merren»).
  Il nome principale si conosce come prima (grado ≥ esiste, di partenza tutti). **Il nome mostrato al giocatore** è
  quello rivelato per ultimo, gli altri noti fra parentesi («Merrow (Merren)»), «????» se non ne conosce nessuno; il
  Master vede il principale e poi tutti gli altri. Vale (`app/png_nomi.py`, `Nomi.maschera`) per i nodi PNG della mappa
  dei legami, i membri e i capi in `GET /api/organizzazioni/pg/{id}`, il datore e i PNG nelle missioni del giocatore,
  i destinatari e le offerte in `/api/offerte`.
- **Il PNG in scontro dall'incontro:** l'incontro della Forgia ha `png: [{id, lato: "alleati" | "nemici"}]` (anche
  senza creature). `POST /api/scontri` con `encounter_id` fa entrare quei PNG (in più a quelli di `png` del corpo, che
  vincono sul lato), `POST /api/scontri/{sid}/aggiungi` anche. Il PNG combatte con la sua scheda: Vita, risorse e status
  restano dopo lo scontro e lo riportano nel successivo. `GET /api/scontri/candidati` ha già `npcs`.
- **L'esemplare diventa PNG:** `POST /api/scontri/{sid}/combattenti/{cid}/diventa-png` `{version, nome?}` → lo
  scontro come gli altri comandi, più `{npc_id, note}`. Il combattente resta con lo stesso id e dalla stessa parte, ora
  `npc:ID`; la storia dell'«Annulla» riparte da qui. Non un esemplare → 422; scontro chiuso o già promosso → 409.
  Fuori dallo scontro: `POST /api/png/da-esemplare/{esemplare_id}` `{nome?}` → 201 `{npc, note}` (409 se l'esemplare
  è in uno scontro in corso o è già stato promosso). Porta nome, livello, statistiche della specie, abilità (proprie e
  della specie, ora sue), Vita e risorse, status, oggetti e ciò che punta all'esemplare; la specie diventa la razza se
  una razza ha quel nome, altrimenti resta scritta (`Npc.specie = {id, nome}`). L'esemplare resta come guscio (non
  vivo, fuori dagli scontri, «Promosso a PNG (D508):» nella descrizione) ed esce dall'incontro.
- **Le organizzazioni:** `PATCH /api/organizzazioni/{id}` accetta `sede_id` (un possedimento; null = nessuna) e
  `nel_regno_id` (un'organizzazione il cui tipo dà la cittadinanza; al più una; non se stessa, non un ciclo → 422).
  Ranghi: `guida: bool` in `POST /api/organizzazioni/{id}/ranghi` e `PATCH /api/organizzazioni/ranghi/{rid}` (più ranghi
  possono guidare; è separato dal capo). Il dettaglio e `GET /api/organizzazioni/pg/{id}` hanno `sede`, `regno` (un
  regno nascosto è «????») e `guida: [{id, nome, membri: [{tipo, id, nome}]}]`; ogni rango ha `guida`.

## Il wizard Incontro con i PNG dell'archivio (D512; solo Master)

- `GET /api/forge/meta` ha `png: [{id, nome, alias: [str], level}]`: i PNG dell'archivio, `nome` come lo vede il Master
  («Merren (Merrow)», `png_nomi`), `alias` per la ricerca.
- `POST /api/forge/preview` con `kind: "encounters"`: la bozza ha `png: [{id, lato}]` come la voce salvata (D508);
  `computed.png` = un elemento per PNG con `{id, lato, name, level, hp, dmg, base, molt, att, weapon, precisione,
  evasione}` (`rules.potenza_png`), oppure `{id, lato, manca: true}` se l'id non è di un PNG (il passo 3 lo ferma, e
  `POST /api/forge/entries` risponde 422). `computed.difficulty` conta i PNG: gli alleati con il gruppo, i nemici con
  le creature; c'è anche con i soli PNG nemici. L'EXP stimata conta anche i PNG nemici, ognuno come una creatura del suo livello di rarità quella del livello (D525), e così la chiusura dell'incontro (`GET /api/forge/encounters/{id}/exp`) e quella dello scontro. Il `summary` della voce dice
  «· N PNG» dopo le creature.
