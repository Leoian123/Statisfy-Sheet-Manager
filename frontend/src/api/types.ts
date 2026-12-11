import type { TipoPortatore } from "../lib/portatori";
import type { Vocabolari } from "../lib/vocabolari";
// Tipi del contratto API v1 (docs/API.md). Il frontend non calcola regole: mostra ciò che riceve.
import type { AbilitaConosciuta, Insight } from "./pgAbilita";
import type { Contributo, Spiegazione } from "./modificatori";
import type { TalentoPosseduto } from "./talenti";
import type { TitoloPosseduto } from "./titoli";
import type { Devozione } from "./devozione";
import type { ClassePosseduta, RazzaPosseduta } from "./classi";

export type Role = "master" | "player";

export interface User {
  id: number;
  username: string;
  display_name: string;
  role: Role;
  /** Password provvisoria data dal Master: finché non la cambia, l'utente vede solo la schermata di cambio. */
  must_change_password?: boolean;
}

export interface LoginResponse {
  token: string;
  user: User;
}

export type SourceKey = "iniziale" | "creazione" | "investiti" | "levelup" | "altro" | "titoli" | "oggetti";

export interface StatRow {
  /** La statistica del catalogo (assente in una riga che il client sta ancora componendo). */
  stat_id?: number | null;
  code: string;
  name: string;
  kind: "base" | "avanzata";
  iniziale: number;
  creazione: number;
  investiti: number;
  levelup: number;
  altro: number;
  /** Bonus fissi dei titoli del catalogo posseduti: calcolato dal server dai titoli (passo 9, D21), mai inserito a mano. */
  titoli: number;
  /** Bonus degli oggetti equipaggiati: calcolato dal server, mai inserito a mano. */
  oggetti: number;
  note?: string | null;
  /** C'è solo se un modificatore (di un'abilità passiva che possiede) tocca il totale: la spiegazione del calcolo (D17). */
  modificatori?: Spiegazione;
  total: number;
}

export type DerivedFmt = "int" | "int1" | "kg" | "pct" | "permin" | "mult" | "dec";

export interface Derived {
  key: string;
  label: string;
  fmt: DerivedFmt;
  base: number;
  bonus: number;
  value: number;
  formula: string;
  explain: string;
  /** C'è solo se un modificatore tocca la derivata (il valore finale o un parametro della formula): il calcolo (D17). */
  modificatori?: Spiegazione;
  src: string;
  note?: string | null;
  /** il tetto che vale adesso per questo personaggio (D69); `tetto` dice se ha tagliato e quale talento lo ha cambiato */
  cap?: number | null;
  tetto?: TettoDerivata;
  /** i termini della formula, ciascuno con il contributo della sua statistica (D113 §5); quelli cambiati da un
   *  modificatore si leggono nel tooltip */
  contributi?: Contributo[];
  disputed: boolean;
}

export type Pvp = "Bianco" | "Grigio" | "Rosso";

/** La chiave di uno slot: le chiavi e i nomi li manda il server (`RulesConfig.slots`, D524). */
export type SlotKey = string;
/** La copia di un oggetto che un portatore ha (D163, revisione 0049): nome e dati letti adesso dalla definizione. */
export interface IstanzaOggetto {
  id: number;
  oggetto_id: number;
  nome: string;
  descrizione: string;
  quantita: number;
  durabilita: number | null;
  durabilita_max: number | null;
  /** l'alternativa di slot in cui è indossata; null = nella borsa */
  alternativa: number | null;
  /** gli slot che occupa adesso; vuoto = nella borsa */
  indossata: SlotKey[];
  impilabile: boolean;
  peso: number | null;
  /** in corone: contratto, il programma non lo legge (D161) */
  valore: number | null;
  categorie: number[];
  /** le categorie con il nome, per la scheda dell'oggetto */
  categorie_nomi?: { id: number; nome: string }[];
  /** la rarità della definizione: chiave, id e nome mostrato (vuoti = senza rarità) */
  rarita?: string | null;
  rarita_id?: number | null;
  rarita_nome?: string;
  archiviato: boolean;
  /** le alternative di slot della definizione (vuoto = non si indossa) */
  slot?: SlotKey[][];
  /** D10, D30: i requisiti che il portatore non raggiunge; si mostrano, non vietano nulla */
  requisiti_mancanti?: RequisitoMancante[];
  /** i testi di ciò che l'oggetto dà (D113, D164) */
  concede?: string[];
  /** D166: l'uso dell'oggetto; `usabile` = lo stato lo permette adesso */
  uso?: UsoIstanza | null;
  /** D507: solo al Master, le parti del testo con la condizione e se il portatore le legge (`descrizione` è il testo
   *  che il portatore legge adesso) */
  parti?: import("./oggettoParti").ParteLetta[];
}
export interface RequisitoMancante { statistica_id: number | null; codice: string; richiesto: number; attuale: number }
export interface UsoOggetto {
  abilita_id: number; nome: string; consuma: boolean; vale_se: "indossato" | "posseduto";
  /** D174: il grado a cui l'oggetto esegue l'abilità (vuoto = 1), qualunque sia quello di chi lo usa */
  grado?: number | null;
  /** D166: la carica sull'istanza (quante ne ha ogni copia; vuoto = nessuna) e in quanti secondi di tempo di gioco
   *  tornano (vuoto = non tornano con il tempo) */
  cariche?: number | null; ricarica_s?: number | null;
  /** D506: il numero fisso al posto delle formule dell'abilità («cura 80»; vuoto = le formule) e se l'uso paga i
   *  costi dell'abilità (no = solo l'azione e la copia, niente Mana) */
  valore?: number | null; costo?: boolean;
  /** solo sulla copia di un portatore: le sue cariche (disponibili, spese, quanto manca) */
  cariche_istanza?: { max: number; disponibili: number; spese: number; ricarica_s: number | null; ricarica_tot_s: number | null } | null;
}
export interface UsoIstanza extends UsoOggetto { usabile: boolean }
/** D344–D350 (revisione 0074): un pet è un esemplare di una specie del bestiario, legato al PG dallo status «Legame
 *  permanente». Statistiche e risorse vengono dalla specie al suo livello (D345); le abilità sono quelle della specie
 *  (`da` = "specie"), quelle che una fonte gli concede adesso (`da` = "concessa", `fonte`: un evento, D386) e le sue
 *  (`da` = "sua", D346). */
export interface AbilitaEsemplare {
  id: number | null; abilita_id: number; nome: string; tipo: string; descrizione: string; grado: number; pct: number; x: number;
  da: "specie" | "concessa" | "sua"; fonte?: string;
}
export interface Esemplare {
  id: number; nome: string; nome_proprio: string | null;
  specie: { id: number; nome: string; rarita: string | null; rarita_nome: string; cavalcabile: boolean; livello_riferimento: number; abbozzo: boolean };
  livello: number; exp_pct: number; viva: boolean; descrizione: string;
  statistiche: { statistica_id: number; codice: string; nome: string; base: number; crescita: number; valore: number }[];
  risorse: { codice: string; nome: string; colore: string; valore: number | null; massimo: number | null }[];
  abilita: AbilitaEsemplare[]; legame_id: number | null;
  /** D362: le maledizioni che ha addosso (le nascoste solo al Master), come la tab della scheda */
  maledizioni: Maledizione[];
  /** D376: la stalla (un possedimento) a cui è affidato; null = con il padrone */
  stalla?: { id: number; nome: string } | null;
  /** D377: il legame con il padrone (0–massimo). Il Master lo vede sempre, con la soglia e se conta nel controllo;
   *  il giocatore solo se la visione glielo dà (null = non lo vede). */
  legame?: { valore: number; massimo: number; soglia?: number; conta?: boolean } | null;
}
/** I pet del PG: il controllo (quanti ne può legare, D350), quanti ne ha, gli esemplari. */
/** `in_campo` (D375): quanti pet il PG può avere in campo insieme in uno scontro (una derivata, di base 1). */
/** `legati` = quelli con il PG (contano nel controllo); `affidati` (D376) = quelli in una stalla. */
export interface Famigli { controllo: number; in_campo?: number; legati: number; affidati?: number; esemplari: Esemplare[] }
/** D341 (revisione 0073): una maledizione è uno status del ramo «Maledizione» addosso al PG: la riga di
 *  `StatusAddosso`, più ciò che fa ai numeri (`effetti`) e ciò che concede (`concede`), da leggere. */
export interface Maledizione extends StatusAddosso { effetti: string[]; concede: string[] }
export interface Reputation { scope: string; target: string; value: number; range: number; label: string }

export interface Combat {
  position: string;
  turn: number;
  /** Le ricariche in corso. Quelle di un'abilità del catalogo portano `abilita_id` (D86: la ricarica è dell'abilità,
   *  una sola per tutte le sue istanze) e il tempo di gioco che manca (`secondi`); `lunga` = non è in turni di scontro
   *  (ore, giorni, mesi, anni: D73) e «Nuovo scontro» non la svuota. Senza `abilita_id` è un promemoria scritto a
   *  mano prima del catalogo. */
  /** `usi` = gli usi già fatti da quando la ricarica è partita (D96), per quelle delle abilità del catalogo. */
  cooldowns: { name: string; turns: number; abilita_id?: number; secondi?: number; lunga?: boolean; usi?: number }[];
  log: string[];
  /** Ora ISO di ogni riga di `log` (parallelo dalla fine; "" = riga senza ora). */
  log_at?: string[];
  /** D511: l'ora del mondo di ogni riga di `log` (parallelo dalla fine; null = riga di prima, senza). */
  log_gioco?: (number | string | null)[];
}

export interface Death {
  lost: number;
  /** il testo del malus e del bonus, ricavato dai due status che la morte applica (vuoto se non applicati) */
  malus: string;
  bonus: string;
  protected: boolean;
  /** i due status ricevuti morendo (nessuno se il livello è protetto); `stack` = quanti ne ha addosso dopo questa
   *  morte: il malus si somma a ogni morte (D57) */
  status?: { id: number; nome: string; descrizione: string; polarita: "buono" | "cattivo"; durata_s: number | null; stack?: number }[];
  /** i nomi degli status persi con la morte */
  persi?: string[];
}

/** Risorse correnti: {chiave: valore}. La chiave è il codice minuscolo della risorsa ("hp", "mp", "sp", "ki"…).
 *  HP, MP e SP ci sono sempre; le altre solo se il personaggio le possiede (vedi `Character.risorse`). */
export interface Resources { hp: number; mp: number; sp: number; [code: string]: number }
export type ResourceKey = string;

/** Come si mostra una risorsa: una barra, oppure un contatore a tacche (le risorse che si accumulano e si spendono). */
export type ResourceLook = "barra" | "tacche";

/** Una risorsa che il personaggio possiede, come la descrive il catalogo: nome, codice, colore e aspetto vengono
 *  dalla definizione. `turno` = quanto cambia a fine turno di scontro (null = in combattimento non si rigenera;
 *  negativo = si disperde). I valori arrivano esatti, con i decimali: si arrotondano solo qui, quando si mostrano. */
export interface OwnedResource {
  id: number; code: string; codice: string; name: string; colore: string; di_sistema: boolean;
  value: number; max: number; aspetto?: ResourceLook; turno: number | null;
}

/** Profilo descrittivo (solo testo, nessun effetto sulle regole). */
export interface Profile {
  eta: string; sesso: string; patria: string; alleanze: string;
  capelli: string; occhi: string; abbigliamento: string; segni: string; statura: string;
}

export interface Character {
  id: number;
  owner_id: number;
  owner_name: string;
  name: string;
  /** Il nome della classe attuale, letto dal catalogo (passo 11); "" se non ha classi del catalogo. */
  classe: string;
  /** Le classi del catalogo che ha acquisito, dalla prima: l'ultima è la classe attuale. */
  classi: ClassePosseduta[];
  /** La razza del catalogo (null finché il Master non la sceglie). */
  razza: RazzaPosseduta | null;
  level: number;
  exp_pct: number;
  /** D291, D298 (revisione 0067): il regno di partenza (un'indicazione) e la cittadinanza, regni per id */
  regno_di_partenza: RegnoBreve | null;
  /** D527: il luogo da cui è partito chi non è partito da un regno */
  luogo_di_partenza: { id: number; nome: string } | null;
  cittadinanza: RegnoBreve | null;
  pvp: Pvp;
  gilda: { nome: string; ruolo: string };
  profile: Profile;
  stats: StatRow[];
  magia: { nucleo: number };  // D398: il grado della skill con il flag «nucleo_magico» (in lettura; non si scrive più)
  resources: Resources;
  risorse: OwnedResource[];
  /** Gli status che il personaggio ha addosso, dentro e fuori dagli scontri (li cambia solo il Master). */
  status: StatusAddosso[];
  /** Le abilità del catalogo che il personaggio conosce (passo 7b): un albero già ordinato, con l'abilità effettiva
   *  di ogni nodo. */
  abilita: AbilitaConosciuta[];
  /** Gli insight applicati (D88): ciò che il programma ha dato da solo quando il personaggio ha ricevuto di nuovo
   *  un'abilità che aveva già. */
  insight?: Insight[];
  /** I titoli del catalogo che possiede (passo 9): nome, rarità, bonus e concessioni letti adesso dal catalogo. */
  titoli: TitoloPosseduto[];
  /** I talenti del catalogo che possiede (passo 10), ognuno con la rarità a cui lo possiede. */
  talenti: TalentoPosseduto[];
  /** D137: gli dei di cui è devoto, con ciò che ognuno dà. */
  devozioni?: Devozione[];
  /** D163: le copie degli oggetti che porta */
  oggetti: IstanzaOggetto[];
  /** D344, D350: gli esemplari legati al PG e il suo controllo */
  famigli: Famigli;
  /** D341: gli status del ramo «Maledizione» che ha addosso (le nascoste solo al Master, D53) */
  maledizioni: Maledizione[];
  reputation: Reputation[];
  combat: Combat;
  death?: Death | null;
  derived: Derived[];
  totals: Record<string, number>;
  free_points: { total: number; used: number; left: number };
  power_rank: string;
  next_talent_level: number;
}

export interface CharacterSummary {
  id: number;
  owner_id: number;
  owner_name: string;
  name: string;
  classe: string;
  level: number;
  exp_pct: number;
  /** D291, D298 (revisione 0067): il regno di partenza (un'indicazione) e la cittadinanza, regni per id */
  regno_di_partenza: RegnoBreve | null;
  /** D527: il luogo da cui è partito chi non è partito da un regno */
  luogo_di_partenza: { id: number; nome: string } | null;
  cittadinanza: RegnoBreve | null;
  pvp: Pvp;
  gilda: { nome: string; ruolo: string };
  power_rank: string;
  hp: number;
  hp_max: number;
}

/** `chiave` = la chiave stabile della scala chiusa (passo 9); `name` e `key` sono quelli di prima. */
export interface RarityDef { name: string; key: string; chiave?: string; grade: number; weapon_base: [number, number | null]; creature_mult: number }
export interface SlotDef { key: SlotKey; label: string; side: "left" | "right" | "bottom" }
/** Un regno come lo mostra la scheda (D291, D298): per id, con il nome di adesso. */
/** D489: un regno nascosto che il PG non conosce arriva come `{id: null, nome: "????", nascosto: true}`. */
export interface RegnoBreve { id: number | null; nome: string; archiviato: boolean; nascosto?: boolean }
/** La carta di un regno (D489), gemella dell'aspetto delle classi (D486): vuoti = non ancora scritti. */
export interface CartaRegno { stile: string; atmosfera: string; adatto_a: string; colore: string; icona: string }
/** Un regno della creazione (`GET /api/regni/partenza`, D291, D489), con le opportunità, l'accesso e la carta. Al
 *  giocatore un regno nascosto arriva come un posto «????»: `id` e `nome` null, testi e carta vuoti. */
export interface RegnoPartenza extends CartaRegno {
  id: number | null; nome: string | null; descrizione: string; opportunita: string;
  accesso: "aperto" | "consigliato" | "chiuso" | "nascosto"; motivo: string;
}

/** Un luogo da cui si può partire (`GET /api/regni/partenza/luoghi`, D527). */
export interface LuogoPartenza { id: number; nome: string; descrizione: string; tipo: string }

export interface RulesConfig {
  creation: { base: number; bonus_points: number; min: number; name_min: number; name_max: number };
  level: { auto_per_level: number; free_per_level: number; talent_every: number; exp_per_level?: number };
  sources: { key: SourceKey; label: string; help: string }[];
  grades: string[];
  rarities: RarityDef[];
  /** la scala chiusa delle rarità, con chiave stabile e nome mostrato (passo 9, D18) */
  rarita?: { chiave: string; nome: string; grado: number }[];
  positions: string[];
  /** D524: i vocabolari chiusi del motore con i loro nomi (app/vocabolari.py) */
  vocabolari: Vocabolari;
  power_ranks: { min: number; name: string }[];
  slots: SlotDef[];
}

export interface PreviewRequest {
  stats: StatRow[];
  magia?: Character["magia"];
  /** D486: la scheda come nascerebbe con questa classe (ciò che concede e la dotazione indossata, D485) */
  classe_id?: number;
  /** D504: la scheda intera del PG (oggetti, status, titoli) con i punti investiti mandati */
  pg_id?: number;
}
export interface PreviewResponse {
  totals: Record<string, number>;
  derived: Derived[];
}

export interface CreateCharacterRequest {
  name: string;
  /** l'id di una classe del catalogo che si sceglie alla creazione (`classiApi.perCreazione`) */
  classe_id: number;
  stats: { STR: number; DEX: number; VIT: number; INT: number };
  /** da dove parte: l'id del regno (`GET /api/regni/partenza`, D291) oppure del luogo (`…/luoghi`, D527), uno solo */
  regno_id?: number;
  luogo_id?: number;
  owner_id?: number;
}


/** La campagna. Le quest non ci sono più (D244, revisione 0060): le missioni sono entità (/api/missioni). */
export interface Campaign {
  id: number;
  name: string;
  session: number;
  master_name: string;
}

/** La fiducia di un PNG: i valori li manda il server (`vocabolari.fiducia`, D524). */
export type Trust = string;

export interface Npc {
  id: number;
  name: string;
  level: number;
  /** Il nome della razza del catalogo, per mostrarlo ("" se non ne ha una). Non si scrive: la razza si sceglie per id. */
  race: string;
  /** La razza del catalogo (passo 11). */
  razza?: { id: number; nome: string } | null;
  place: string;
  /** D496: il possedimento dove vive, per id (facoltativo; `place` resta la zona scritta del generatore). */
  possedimento?: { id: number; nome: string } | null;
  /** D508: dove si trova adesso (in custodia, in arresto…), per id e separato da dove vive. */
  si_trova?: { id: number; nome: string } | null;
  /** D508: la specie da cui viene, se è stato un esemplare (resta scritta anche senza una razza con quel nome). */
  specie?: { id: number; nome: string } | null;
  /** D508: gli altri nomi; ognuno si rivela come un dato («Rivela a…»). */
  alias?: { id: number; nome: string }[];
  role: string;
  trust: Trust;
  knows: string;
  debts: string;
  last: string;
  secret: string;
  history: { session: number; text: string; at: string }[];
  /** Sezione PNG: comparsa → scheda → completa. I PNG scritti a mano prima della sezione sono «completa» senza scheda. */
  dettaglio?: "comparsa" | "scheda" | "completa";
  scheda?: import("./png").Scheda | null;
  /** D137: gli dei di cui è devoto, con ciò che ognuno dà. */
  devozioni?: Devozione[];
  /** D282: i titoli e le classi, come per un PG (la classe attuale è l'ultima). */
  titoli?: TitoloPosseduto[];
  classi?: ClassePosseduta[];
}

export interface Issue {
  id: number;
  title: string;
  text: string;
  sev: "bad" | "warn";
  resolved: boolean;
  decision: string | null;
}

/* ---------- Tavolo: tiri d100 e richieste del Master (/api/table) ---------- */
/** «Abilità» = un'abilità del catalogo che il PG conosce, allegata con l'id della sua istanza (un nodo, D10).
 *  «Skill» e «Skill attiva» restano solo nei tiri fatti prima del catalogo: non si allegano più. */
export type RollModKind = "Abilità" | "Titolo" | "Talento" | "Fortuna" | "Oggetto" | "Derivata" | "Skill" | "Skill attiva";
/** Allegato a un tiro: modificatore intero tra −999 e 999. Un'abilità si indica con `istanza_id` (il nome lo mette
 *  il server quando mostra il tiro, con il grado del nodo); un titolo con `titolo_id`, un titolo del catalogo che il PG
 *  possiede (passo 9); un talento con `talento_id`, allo stesso modo (passo 10). Solo il Bonus Fortuna, che è un
 *  valore derivato e non un'entità, si indica con `name`. D499: un oggetto con `istanza_id` (la copia posseduta), un valore
 *  derivato della scheda con `key`. */
export interface RollMod { kind: RollModKind; name: string; mod: number; text: string; istanza_id?: number; grado?: number; titolo_id?: number; talento_id?: number; oggetto_id?: number; key?: string }
/** D499: l'esito calcolato con una soglia: riuscito se il totale è ≥ soglia (sopra) o ≤ soglia (sotto). */
export interface RollEsito { riuscito: boolean; margine: number }
/** D499: la rettifica del Master su un tiro: un bonus o malus e/o una soglia nuova, con il motivo. */
export interface RollRettifica { id: number; mod: number; soglia: number | null; motivo: string; at: string }
/** Dichiarazione prima del tiro: "sopra" (critico 91–99, supercritico 100) o "sotto" (critico 2–9, supercritico 1). */
export type RollCall = "sopra" | "sotto";
/** Critico calcolato dal server sul naturale e sulla dichiarazione; null = nessun critico. */
export type RollCrit = "critico" | "supercritico" | null;
/** Tiro d100 generato dal server: decine 0–9 (00–90), unità 0–9, naturale 1–100 (00 + 0 = 100). */
export interface Roll {
  id: number;
  char_id: number | null;
  char_name: string;
  by: "giocatore" | "master";
  author_id: number;
  author_name: string;
  reason: string;
  tens: number;
  units: number;
  natural: number;
  mods: RollMod[];
  total: number;
  /** null solo per i tiri del Master senza dichiarazione (e per i tiri di prima dei critici). */
  call: RollCall | null;
  crit: RollCrit;
  secret: boolean;
  request_id: number | null;
  created_at: string;
  /** D504: l'ora del mondo del tiro (il presente del PG); null per i tiri di prima */
  ora_gioco?: number | null;
  /** D499: la soglia chiesta dal Master (null = tiro libero, decide il Master) */
  soglia: number | null;
  rettifiche: RollRettifica[];
  totale_finale: number;
  soglia_finale: number | null;
  esito: RollEsito | null;
}
export type RollRequestStatus = "aperta" | "risolta";
export interface RollRequest {
  id: number;
  char_id: number;
  char_name: string;
  what: string;
  note: string;
  status: RollRequestStatus;
  roll_id: number | null;
  roll_total: number | null;
  roll_natural: number | null;
  roll_crit: RollCrit;
  soglia: number | null;
  call: RollCall | null;
  roll_esito: RollEsito | null;
  created_at: string;
}
export interface CharRollRequest { call: RollCall; reason?: string; mods?: RollMod[]; request_id?: number | null }

/** Uno status addosso a un portatore: la durata è in secondi (`null` = perenne), `turni` la stessa in turni di
 *  scontro (0 = perenne). */
export interface StatusAddosso {
  /** null = posseduto come tratto (`tratto`): non è un'istanza, non si modifica e non si toglie */
  id: number | null; status_id: number; nome: string; descrizione: string; polarita: "buono" | "cattivo";
  durata_s: number | null; turni: number; stack: number; valore: number;
  /** a cosa si riferisce, come si mostra: la statistica modificata o il nome del tipo di danno */
  chiave: string;
  /** il tipo di danno a cui si riferisce, come riferimento del catalogo (un tipo di sistema o `voce:<id>`) */
  tipo_danno?: string | null;
  origine_voce_id: number | null; applicata_at: string;
  /** l'origine (D55): come è arrivato (`mano` = dato dal Master, `abilita` = da un'abilità usata, `sistema` = dal
   *  programma: morte, combinazione, soglia; vuoto = non registrato) e, per un'abilità, il suo nome e il PG che l'ha usata */
  veicolo?: "mano" | "abilita" | "sistema" | null;
  /** `origine_pg_abilita_id` = l'istanza che l'ha causato; `origine_abilita` = il nome della sua definizione, letto
   *  adesso dal catalogo (non è salvato). Vuoti per ciò che non è un'abilità del catalogo (l'attacco di una creatura). */
  origine_pg_abilita_id?: number | null;
  /** La statistica del catalogo a cui lo status si riferisce (una «Modifica» di STR), per id; `chiave` ne è il nome. */
  statistica_id?: number | null;
  origine_abilita?: string | null; usata_da_pg_id?: number | null; usata_da?: string | null;
  /** falso = il giocatore non lo vede (lo riceve solo il Master) */
  visibile?: boolean;
  /** i comportamenti dello status (es. `scudo`): uno scudo si riconosce da qui, mai dal nome */
  flags?: string[];
  /** passo 9: lo ha perché una fonte che possiede (un titolo) glielo concede come tratto; lo perde con la fonte */
  tratto?: FonteTratto | null;
  /** D89: lo status limita un'abilità del personaggio a un grado usabile; `rami` = moltiplicatore del progresso dei
   *  rami che ne discendono (1 = nessun effetto, 0 = fermi) */
  blocco?: { abilita_id: number; abilita: string; grado: number; rami: number } | null;
  /** D124: la durata è «finché l'origine lo mantiene» (`durata_s` è vuoto e il tempo non la fa scadere) */
  finche_origine?: boolean;
  /** chi l'ha causato e, con `finche_origine`, chi lo mantiene: un portatore, per id (il nome letto adesso) */
  origine?: { tipo: TipoPortatore; id: number; nome: string } | null;
}
/** Da dove viene un'abilità o uno status concesso da una fonte. `vincolata` (D80): lo ha solo finché ha la fonte.
 *  La fonte può essere uno status (D81); se il giocatore non lo vede (D53) `nascosta` è vero, `fonte_id` è vuoto e
 *  `fonte` è un testo generico. */
export interface FonteTratto { concessione_id: number; fonte_id: number | null; fonte: string; fonte_tipo: string; vincolata?: boolean; nascosta?: boolean }
/** Il tetto di una derivata (D69: critico e blocco): quello che vale adesso, se ha tagliato il valore, chi lo ha cambiato. */
export interface TettoDerivata {
  predefinito: number; valore: number; tagliato: boolean; prima: number;
  cambiato_da: { id: number | null; nome: string | null; passiva: string | null }[];
}
