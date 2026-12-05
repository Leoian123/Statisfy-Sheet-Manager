// Meccanica strutturata delle abilità (backend: app/mech.py). Il vocabolario completo (etichette italiane,
// modelli, catalogo degli status) arriva da GET /forge/meta → `mech` (solo Master).

export type MechEvent =
  | "al_lancio" | "inizio_turno" | "fine_turno" | "quando_colpito" | "quando_colpisce" | "uccide" | "muore"
  | "morte_alleato" | "azione_nemica" | "dopo_abilita" | "soglia_hp" | "passivo";
/** `pet` (D378): i propri pet di chi agisce, le abilità di comando (D351). */
export type MechSide = "se" | "alleato" | "nemico" | "qualsiasi" | "pet";
export type MechShape = "singolo" | "area" | "catena" | "casuale" | "tutti";
export type MechReach = "mischia" | "distanza" | "a_vista";
export type MechOp =
  | "danno" | "cura" | "danno_e_cura" | "scudo" | "status_applica" | "status_rimuovi" | "status_consuma" | "stat_mod"
  | "evoca" | "sposta" | "interrompi" | "reindirizza" | "dispel" | "risorsa" | "ruba_buff" | "cd_mod" | "turno_mod"
  | "copia" | "campo" | "esegui_sotto" | "resuscita" | "salvavita" | "legame" | "riflesso" | "doma"
  | "rivela" | "narrativo";
/** "potenza": nei miracoli e negli effetti che una passiva aggiunge a un miracolo in uso (D199), `pct% × potenza` con `pct` = 100 se non indicato; potenza =
 *  `(1 + c × (grado − 1)) × (a + b × Fede)` (D16, D27, D67). */
export type MechBase = "fissa" | "intervallo" | "dadi" | "incantesimo" | "arma" | "pct_hp" | "pct_danno" | "pct_eccesso" | "potenza";
export type MechKind = "incantesimo" | "miracolo" | "skill" | "attacco" | "passiva";
export type MechTiming = "mio_turno" | "reazione" | "entrambi";
export type MechActionSlot = "principale" | "bonus" | "libera" | "reazione";
export type MechDuration = "istantaneo" | "turni" | "mantenuto" | "canalizzato";

export interface MechTrigger { evento: MechEvent; chi?: "se" | "bersaglio"; abilita?: string; soglia?: number }
export interface MechTarget { lato: MechSide; forma: MechShape; n?: number; raggio?: number; calo?: number; portata?: MechReach }
export interface MechFormula {
  base: MechBase; min?: number; max?: number; dadi?: string; pct?: number; di?: "se" | "bersaglio";
  quale?: "max" | "attuale" | "mancante"; molt?: "nessuno" | "moltMag" | "moltFis" | "efficacia" | "grado_sfera" | "statistica"; tipo?: string;
  penetrazione?: number;
  /** molt «grado_sfera» (D63): di quale sfera si legge il grado (il nome o il codice; il server lo salva per id).
   *  Vuota = l'unica sfera dell'incantesimo. */
  sfera?: string;
  /** molt «statistica» (D193): la statistica di chi usa che la formula legge (il codice o il nome; il server la salva
   *  per id) e il coefficiente (vuoto = 1): il valore si moltiplica per coefficiente × statistica. */
  stat?: string; coeff?: number;
}
/** Gli status in una meccanica si indicano **per id** (D1, D4, D356): `voce:<id>` nei campi `status` (azione,
 *  condizione, scaling, costo in stack, combo), l'id nell'applicazione. Un nome che il catalogo non ha (scritto prima)
 *  resta testo: l'editor lo segna da sostituire. Funzioni in lib/statusMech.ts. */
export interface MechCondition {
  soggetto: "se" | "bersaglio"; test: string; status?: string; valore?: number; testo?: string; entro?: number;
}
/** `sfera`: solo con `da: "grado_sfera"` (D63), come in `MechFormula`. */
export interface MechScaling { da: string; status?: string; evento?: string; sfera?: string; passo: number; max?: number }
/** **L'applicazione di uno status in una meccanica** (D4, D131): la forma comune di ogni veicolo (`Applicazione`
 *  del catalogo degli status). Lo status è il suo id (D4, D356). La durata è in secondi
 *  (`durata_s`, un turno = 6), `perenne` o `finche_origine` (D124); nessuna = la durata suggerita dello status. */
export interface MechApplication {
  status_id: string | number; durata_s?: number | null; perenne?: boolean; finche_origine?: boolean; stack?: number;
  valore?: number; probabilita?: number;
}
export interface MechAction {
  op: MechOp; status?: string; stack?: number; turni?: number; stat?: string; valore?: number; pct?: number;
  /** status_applica (D131): status, durata, stack, intensità e probabilità stanno qui, nella forma comune */
  applicazione?: MechApplication;
  /** op «risorsa»: codice minuscolo di una risorsa del catalogo ("mp", "ki"…) */
  risorsa?: string; modo?: string; nome?: string; hp?: number; eccesso_scudo?: boolean;
  polarita?: "" | "buono" | "cattivo"; testo?: string;
}
export interface MechEffect {
  trigger: MechTrigger; bersaglio: MechTarget; azione: MechAction; formula?: MechFormula | null;
  condizioni?: MechCondition[]; scaling?: MechScaling[]; probabilita?: number; critico?: number; ritardo?: number;
  figli?: MechEffect[];
}
/** `risorsa`: codice di una risorsa del catalogo (MP, KI…: l'elenco arriva dal server in `MechVocabulary.resources`),
 *  oppure "stack" (stack di uno status) o "cariche". */
export interface MechCost { risorsa: string; valore: number; per: "lancio" | "turno"; status?: string }

/** Le unità di una ricarica (D73): i turni di scontro oppure tempo di gioco, anche molto lungo. Tutte si contano sul
 *  tempo di gioco che passa per il personaggio, mai sull'ora reale. */
export type MechCdUnit = "turni" | "minuti" | "ore" | "giorni" | "settimana" | "mesi" | "anni";
/** Costi che non sono una risorsa. */
export const SPECIAL_COSTS = new Set(["stack", "cariche"]);
/** Vero se il costo è in una risorsa del catalogo (qualunque: nessun elenco fisso). */
export const isResourceCost = (risorsa: string) => !SPECIAL_COSTS.has(risorsa);
export interface Mech {
  v: 1; tipo: MechKind; costi?: MechCost[]; cooldown?: { valore: number; unita: MechCdUnit };
  usi?: { n: number; per: "scontro" | "giorno" } | null; timing?: MechTiming; azione?: MechActionSlot;
  durata?: { tipo: MechDuration; turni?: number; interrompibile?: boolean }; tiro_colpire?: boolean; rischio?: number;
  etichette?: string[]; effetti: MechEffect[];
  interazioni?: { dopo: string; entro_turni: number; consuma_status?: string; effetto: MechEffect }[];
  rider?: { etichetta: string; effetto?: MechEffect | null; grado?: number }[]; fusione?: string[];
}

/** `miracolo`: lo stesso modello convertito per un miracolo (D27): i valori usano la base `potenza` e `potenza_a`,
 *  `potenza_b` sono i due numeri che lo riproducono. null = il modello non ha valori da convertire. */
export interface MechTemplate {
  id: string; cat: number; gruppo: string; nome: string; desc: string; mech: Mech;
  miracolo?: { mech: Mech; potenza_a: number; potenza_b: number } | null;
}
/** Uno status che l'editor delle meccaniche può scegliere (`vocab.status.status`, chiave = l'id scritto come testo).
 *  `abbozzo` (D356): nato al volo dall'editor, da completare nel catalogo. */
export interface StatusDef {
  id: number; nome: string; alias?: string[]; abbozzo?: boolean;
  polarita: "buono" | "cattivo" | "neutro"; desc: string; mod?: Record<string, boolean>; stack_max?: number; soglia?: number;
  diventa?: string; tipo?: string;
}
/** **D368: una voce che una meccanica indica**, nel vocabolario per id dell'editor (`vocab.voci`): il nome e gli altri
 *  nomi servono a mostrarla e a cercarla; `gruppo` raggruppa il menu; `abbozzo` = nata al volo, da completare. */
export interface VoceMech { nome: string; alias?: string[]; gruppo?: string; abbozzo?: boolean; desc?: string }
/** Le voci di un tipo: chiave = il riferimento **come si scrive nella meccanica** (`voce:<id>`, oppure il codice del
 *  motore: `fisico`, `precisione`, `attacco`). Funzioni pure in lib/vociMech.ts. */
export type CatalogoVoci = Record<string, VoceMech>;
/** Ogni tipo di voce che l'editor delle meccaniche sceglie per id (backend: `abilita.voci_editor`). Gli status hanno il
 *  loro (`status.status`, D356). `etichette` comprende le sfere e gli dei, che una meccanica usa anche come etichette. */
export interface VociMech {
  tipi_danno: CatalogoVoci; statistiche: CatalogoVoci; stat_combattimento: CatalogoVoci; sfere: CatalogoVoci;
  risorse: CatalogoVoci; abilita: CatalogoVoci; specie: CatalogoVoci; etichette: CatalogoVoci;
}
/** Vocabolario: chiave → etichetta italiana. */
export interface MechVocabulary {
  events: Record<MechEvent, string>; reactive: MechEvent[]; sides: Record<MechSide, string>; shapes: Record<MechShape, string>;
  reach: Record<MechReach, string>; ops: Record<MechOp, string>; bases: Record<MechBase, string>; mults: Record<string, string>;
  damage_types: string[]; tests: Record<string, string>; scales: Record<string, string>; timings: Record<MechTiming, string>;
  actions: Record<MechActionSlot, string>; durations: Record<MechDuration, string>; resources: Record<string, string>;
  cd_units: Record<string, string>; cd_max?: number; kinds: Record<MechKind, string>; max_effects: number;
  /** D461: la durata di un turno di scontro, in secondi (la regola `turno_secondi`). */
  turno_secondi?: number;
  status: { status: Record<string, StatusDef>; modifiers: Record<string, string> };
  /** D368: ogni altra voce, per id */
  voci: VociMech;
  templates: MechTemplate[];
}
