// API della Forgia del Master (/api/forge, solo Master). Le regole e i calcoli sono tutti nel backend:
// il frontend tiene la bozza del wizard e chiede al server validazione per passo e valori dell'anteprima.
import type { TipoPortatore } from "../lib/portatori";
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { TempoEsito } from "./tempo";

export type ForgeKind = Risposte["ForgeKind"];
export type ForgeOggetti = Risposte["ForgeOggetti"];
export type ExpMode = Risposte["ExpMode"];
/** Bozza libera di un wizard (campi del modulo). */
export type Draft = Record<string, any>;
export type Computed = Record<string, any>;

export type Opt = Risposte["Opt"];
export type ForgeRarity = Risposte["ForgeRarity"];
export type ForgeChar = Risposte["ForgeChar"];
export type ForgePng = Risposte["ForgePng"];
export type Sphere = Risposte["Sphere"];
export type God = Risposte["God"];
export type ForgeMeta = Risposte["ForgeMeta"];
export type ForgeConcedibili = Risposte["ForgeConcedibili"];
export type ForgePreview = Risposte["ForgePreview"];
export type EncounterClosed = Risposte["EncounterClosed"];
/** `data` è la bozza del wizard: la sua forma la decide il tipo di voce, quindi resta aperta. */
export type ForgeEntry = Omit<Risposte["ForgeEntry"], "data"> & { data: Draft };
export type DropRow = Risposte["DropRow"];
export type DropProfile = Risposte["DropProfile"];
export type ExpRow = Risposte["ExpRow"];
export type AssignPreview = Risposte["AssignPreview"];
export type BoardPc = Risposte["BoardPc"];
export type LiveCreature = Risposte["LiveCreature"];
export type EsemplareIncontro = Risposte["EsemplareIncontro"];
export type BoardEncounter = Omit<Risposte["BoardEncounter"], "data"> & { data: Draft };
export type RestEsito = Risposte["RestEsito"];
export type Board = Omit<Risposte["Board"], "library" | "encounters"> & { library: ForgeEntry[]; encounters: BoardEncounter[] };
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
