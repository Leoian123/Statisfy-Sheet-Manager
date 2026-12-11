// API della Forgia del Master (/api/forge, solo Master). Le regole e i calcoli sono tutti nel backend:
// il frontend tiene la bozza del wizard e chiede al server validazione per passo e valori dell'anteprima.
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";
import type { MechVocabulary } from "./mech";
import type { SlotDef } from "./types";
import type { TempoEsito } from "./tempo";
import type { SpecieProposta } from "../lib/bestiario";

export type ForgeKind = "skills" | "classes" | "races" | "titles" | "npcs" | "encounters" | "spells" | "miracles" | "items";
/** Il wizard Oggetto (oggetti, pacchetto C): fra che cosa sceglie, per id. */
export interface ForgeOggetti {
  categorie: { id: number; nome: string; genitori: number[]; archiviata: boolean }[];
  slot: SlotDef[];
  statistiche: { id: number; codice: string; nome: string }[];
  quantita_max: number; copie_max: number;
}
export type ExpMode = "intera" | "divisa";
/** Bozza libera di un wizard (campi del modulo). */
export type Draft = Record<string, any>;
export type Computed = Record<string, any>;

export interface Opt { v: string; l: string; sub?: string }
/** `key` = la forma per i colori; `chiave` = la chiave della scala, quella che si salva (D68: le creature di un incontro). */
export interface ForgeRarity { name: string; key: string; chiave: string; grade: number; creature_mult: number; weapon_base: [number, number | null] }
export interface ForgeChar { id: number; name: string; level: number; classe: string; exp_pct: number }
/** D512: un PNG dell'archivio che il wizard Incontro può far combattere (D508). */
export interface ForgePng { id: number; nome: string; alias: string[]; level: number }
export interface Sphere { key: string; it: string; field: string; pure?: boolean }
/** `domain_root` = il dominio da cui il suo deriva per primo (D152: «Luce» per Solaria, che ha «Sole»). */
export interface God { key: string; name: string; domain: string; domain_root: string; epithet: string; sphere: string; tone: string; affine: string[]; vows: string[] }

export interface ForgeMeta {
  stats: { code: string; name: string }[];
  skill_types: string[];
  acquire: Opt[];
  grade1_rule: Record<string, string>;
  weapon_grade_rows: { what: string; unit: string; vals: number[] }[];
  class_types: Opt[];
  talent_levels: number[];
  race_templates: { name: string; origin: string; desc: string; rel?: { race: string; rel: string }[] }[];
  race_origins_extra: string[];
  relations: string[];
  title_acq: Record<string, string>;
  title_examples: Record<string, string>;
  title_effects: string[];
  trust: string[];
  sizes: { v: string; m: number }[];
  environments: string[];
  difficulty: { max: number | null; label: string; tone: string }[];
  drop_kinds: { name: string; text: string; up: number; same: number; down: number }[];
  exp_modes: ExpMode[];
  spheres: Sphere[];
  spell_roles: string[];
  spell_origins: { key: string; name: string; text: string; skill: boolean }[];
  compat_notes: Record<string, string>;
  metamagic: { key: string; name: string; en: string; lv: number; text: string }[];
  sphere_meta: Record<string, { name: string; text: string }>;
  sphere_meta_lv: number;
  zones: { key: string; name: string; plus?: string; minus?: string }[];
  ley_lines: { v: number; name: string; surge: number }[];
  gods: God[];
  natures: { key: string; name: string; text: string; base?: [number, number] }[];
  favor: { v: number; name: string }[];
  against: { key: string; name: string; text: string; from_text?: boolean }[];
  spell_max_level: number;
  /** D461: i numeri delle regole della magia che i testi d'aiuto della Forgia citano */
  magia_regole?: { lancio_divisore: number; combinazione_tempo: number; ricarica_divisore: number; ricarica_minima: number;
                   zona_sintonia: number };
  kinds: { key: ForgeKind; label: string }[];
  steps: Record<ForgeKind, string[]>;
  rarities: ForgeRarity[];
  /** D68: ciò che ogni specie del Bestiario propone a una riga di creature di un incontro */
  bestiario: SpecieProposta[];
  roman: string[];
  grades: string[];
  stat_codes: string[];
  characters: ForgeChar[];
  /** D502: gli id dei PG del gruppo (o di quelli al tavolo, D406), per «Tutto il gruppo» del wizard Incontro */
  gruppo?: number[];
  /** D512: i PNG dell'archivio per il wizard Incontro; `nome` come lo vede il Master («Merren (Merrow)»), `alias` per la ricerca */
  png?: ForgePng[];
  library_skills: { name: string; type: string; mode: string }[];
  known_titles: { name: string; rarity: string }[];
  classes: string[];
  races: string[];
  kingdoms: string[];
  session: number;
  assignable: ForgeKind[];
  /** Il wizard Oggetto (assente nella modalità dimostrativa) */
  oggetti?: ForgeOggetti;
  /** D357: ciò che i wizard Classe, Razza e Titolo concedono, per id (assente nella modalità dimostrativa) */
  concedibili?: ForgeConcedibili;
  /** Vocabolario della meccanica strutturata (passo Meccanica): assente nella modalità demo */
  mech?: MechVocabulary;
}

/** D357: le abilità (con `lingua` = della categoria «Lingua») e gli oggetti del catalogo; `lingua` = l'id della
 *  categoria delle lingue, null se non c'è. */
export interface ForgeConcedibili {
  abilita: { id: number; nome: string; tipo: string; x: number; archiviata: boolean; lingua: boolean }[];
  oggetti: { id: number; nome: string; archiviata: boolean }[];
  lingua: number | null;
}

export interface ForgePreview { kind: ForgeKind; steps: string[]; first_bad: number; computed: Computed }

export interface EncounterClosed {
  mode: ExpMode; at: string; session: number; text: string;
  results: ExpRow[];
}
export interface ForgeEntry {
  id: number; kind: ForgeKind; name: string; summary: string; data: Draft;
  assigned_to: number | null; assigned_name: string | null; npc_id: number | null;
  /** Skill, incantesimi e miracoli: la definizione nel catalogo delle abilità (Mondo → Abilità). */
  abilita_id?: number | null;
  /** Oggetti (pacchetto C): la definizione nel catalogo degli oggetti (Mondo → Catalogo → Oggetti). */
  oggetto_id?: number | null;
  closed: EncounterClosed | null; session: number; created_at: string;
}
export interface DropRow { from: number; to: number; what: string; rarity: string }
export interface DropProfile {
  kind: string; text: string; top: string; rows: DropRow[]; rolls: number; corone: number; scellini: number;
  mats: { name: string; qty: number; rarity: string }[];
}
export interface ExpRow {
  id: number; name: string; level: number; exp_pct: number; full: number; pct: number;
  after_level: number; after_exp: number; ups: number;
}

export interface AssignPreview {
  error: string; issues: string[]; replaces: string | null; unmet: string[];
  /** Solo da leggere: il grado del PG nelle sfere dell'incantesimo. Non blocca nulla e non chiede di forzare. */
  info?: string[];
  lines: { code: string; missing: boolean; delta: number; before?: number; after?: number; total_before?: number; total_after?: number }[];
}
export interface BoardPc {
  id: number; name: string; classe: string; owner_name: string; level: number; exp_pct: number; power_rank: string;
  resources: Record<string, number>; maxes: Record<string, number>; dead: boolean;
  /** le risorse che possiede, per id del catalogo: per la rettifica del Master (D225) */
  risorse: { id: number; codice: string; cur: number; max: number }[];
  /** gli status che ha addosso, anche quelli nascosti al giocatore (`visibile: false`) */
  status: { id: number | null; nome: string; polarita: "buono" | "cattivo"; durata_s: number | null; turni: number; stack: number; visibile: boolean }[];
}
export interface LiveCreature { name: string; count: number; rarity: string; level: number }
/** Un esemplare nato all'«Avvia» dell'incontro (D234): la sua vita e le risorse per la rettifica del Master (D225). */
export interface EsemplareIncontro {
  id: number; nome: string; specie: string; livello: number; viva: boolean; hp: number; hp_max: number;
  risorse: { id: number; codice: string; cur: number; max: number }[];
}
export interface BoardEncounter extends ForgeEntry {
  live: { active?: boolean; turn?: number };
  creatures: LiveCreature[];
  /** vuoto finché l'incontro non è stato avviato */
  esemplari: EsemplareIncontro[];
}
/** Esito del «Riposo del gruppo» (D56): come «Il tempo passa», più gli status che il riposo ha tolto a ognuno. */
export interface RestEsito {
  rested: { id: number; name: string }[]; secondi: number; contesto: { id: number; nome: string };
  personaggi: (TempoEsito["personaggi"][number] & { tolti: string[] })[];
}
export interface Board {
  campaign: { name: string; session: number; master_name: string } | null;
  party: BoardPc[];
  npcs: { id: number; name: string; level: number; role: string; place: string; trust: string; last: string }[];
  encounters: BoardEncounter[];
  active_encounter_id: number | null;
  library: ForgeEntry[];
  counts: Record<ForgeKind, number>;
  log: { at: string; text: string; entry_id: number; kind: ForgeKind }[];
}
export type LiveAction = "start" | "stop" | "next_turn";

const enc = encodeURIComponent;

export const forgeApi = {
  meta: () => request<ForgeMeta>("GET", "/forge/meta"),
  library: () => request<ForgeEntry[]>("GET", "/forge/library"),
  preview: (kind: ForgeKind, draft: Draft) => request<ForgePreview>("POST", "/forge/preview", { kind, draft }),
  save: (kind: ForgeKind, draft: Draft) => request<{ entry: ForgeEntry; messages: string[] }>("POST", "/forge/entries", { kind, draft }),
  /** D502: «Apri / Modifica» della libreria: riscrive la voce (stessa validazione del salvataggio), l'id resta */
  update: (id: number, kind: ForgeKind, draft: Draft) => request<{ entry: ForgeEntry; messages: string[] }>("PUT", `/forge/entries/${enc(id)}`, { kind, draft }),
  remove: (id: number) => request<void>("DELETE", `/forge/entries/${enc(id)}`),
  dropProfile: (creatures: Draft[]) => request<DropProfile>("POST", "/forge/drop-profile", { creatures }),
  dropRoll: (profile: DropProfile) => request<{ rolls: { d100: number; what: string; rarity: string }[]; text: string }>("POST", "/forge/drop-roll", { profile }),
  encounterExp: (id: number, mode: ExpMode) => request<{ mode: ExpMode; party: number; rows: ExpRow[] }>("GET", `/forge/encounters/${enc(id)}/exp?mode=${enc(mode)}`),
  board: () => request<Board>("GET", "/forge/board"),
  assignPreview: (id: number, charId: number) => request<AssignPreview>("GET", `/forge/entries/${enc(id)}/assign-preview?char_id=${enc(charId)}`),
  assign: (id: number, charId: number, force = false) =>
    request<{ entry: ForgeEntry; messages: string[] }>("POST", `/forge/entries/${enc(id)}/assign`, { char_id: charId, force }),
  /** «Avvia», sospendi, «Turno successivo» (D234–D237). Il turno fa passare 6 secondi per i PG del gruppo e gli
   *  esemplari: `personaggi` come «Il tempo passa». */
  live: (id: number, action: LiveAction) =>
    request<{ entry: ForgeEntry; message: string; personaggi: TempoEsito["personaggi"] }>("POST", `/forge/encounters/${enc(id)}/live`, { action }),
  /** Riposo (D56): per i PG scelti (senza charIds tutto il gruppo) passa il tempo nel contesto del riposo, per
   *  `secondi` (senza, la durata proposta dal catalogo). Le risorse si rigenerano con le regole di quel contesto, gli
   *  status scalano e scadono, e alla fine si tolgono quelli che il riposo rimuove. */
  /** `muoveOrologio` (D268): falso = riposano solo i portatori scelti, l'orologio della campagna resta */
  partyRest: (charIds?: number[], secondi?: number, altri: { tipo: TipoPortatore; id: number }[] = [], muoveOrologio = true) =>
    request<RestEsito>("POST", "/forge/party/rest", { ...(charIds ? { char_ids: charIds } : {}), ...(altri.length ? { portatori: altri } : {}),
      ...(secondi ? { secondi } : {}), ...(muoveOrologio ? {} : { muove_orologio: false }) }),
  closeEncounter: (id: number, mode: ExpMode) =>
    request<{ entry: ForgeEntry; results: ExpRow[]; messages: string[] }>("POST", `/forge/encounters/${enc(id)}/close`, { mode }),
};
