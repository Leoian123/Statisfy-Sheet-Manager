// API della mappa dei legami (/api/legami) e dei suoi segreti (/api/legami/segreti, solo Master).
// Chi vede cosa lo decide il server: qui solo tipi e chiamate.
import { request } from "./client";

export type Tono = "positivo" | "neutro" | "teso" | "negativo";
/** D370: un legame lo vedono l'autore e il Master («nessuno») o, in più, i PG a cui il Master l'ha rivelato («alcuni»). */
export type Visibilita = "nessuno" | "alcuni";
/** D496: anche organizzazioni (regni compresi) e possedimenti sono capi di un legame. */
export type TipoNodo = "pg" | "png" | "persona" | "org" | "pos";

/** `nascosto`: il Master l'ha tolto dalla scelta per i legami nuovi (quelli esistenti lo tengono). */
export interface TipoLegame { key: string; label: string; tono: Tono; nascosto?: boolean }

export interface Nodo {
  key: string;            // "pg:3", "png:12", "per:5"
  tipo: TipoNodo;
  id: number;
  nome: string;
  sotto: string;
  mio: boolean;           // il PG di chi guarda
  morto: boolean;
  scritta_da?: string;    // persona: chi l'ha scritta
  char_id?: number | null;
  npc_id?: number | null; // persona, vista del Master: PNG collegato
  alias?: { id: number; nome: string; scritta_da: string }[]; // PNG, vista del Master: persone dei giocatori collegate
  /** PNG con ritratto: versione del gettone (l'immagine si chiede a parte con legamiApi.gettoni). */
  gettone?: string | null;
  version?: number;
}

/** Verità dietro un legame. `rivelato_a` c'è solo per il Master. */
export interface Segreto { id: number; legame_id: number; tipo: string | null; nota: string; rivelato_a?: number[]; version: number }

export interface Legame {
  id: number;
  da: string;
  a: string;
  tipo: string;
  nota: string;
  reciproco: boolean;
  char_id: number | null;   // null = del Master
  autore: string;
  mio: boolean;             // chi guarda può modificarlo
  visibilita: Visibilita;
  visibile_a: number[];     // solo per il Master
  segreto: Segreto | null;
  scoperto: boolean;        // segreto rivelato a chi guarda
  version: number;
  updated_at: string;
}

export interface Scelta { key: string; tipo: TipoNodo; nome: string; sotto: string }
export type Posizioni = Record<string, { x: number; y: number }>;

export interface Mappa {
  vista: "master" | "giocatore";
  pg: number | null;
  anteprima: boolean;
  tipi: TipoLegame[];
  nodi: Nodo[];
  legami: Legame[];
  scelte: Scelta[];
  pg_tutti: { id: number; nome: string }[];
  png_tutti: { id: number; nome: string }[];
  da_collegare: Nodo[];
  /** Vista per la disposizione salvata ("master", "come:3", "pg:3") e le posizioni dei nodi spostati a mano. */
  chiave_disposizione: string;
  disposizione: Posizioni;
}

export interface LegameIn {
  char_id?: number | null;
  da: string;
  a: string;
  tipo: string;
  nota: string;
  reciproco: boolean;
  /** Solo Master: i giocatori non scelgono chi vede i loro legami. */
  visibilita?: Visibilita;
  visibile_a?: number[];
}

export interface SegretoIn { legame_id: number; tipo: string | null; nota: string; rivelato_a: number[] }

const q = (o: Record<string, number | null | undefined>) => {
  const s = Object.entries(o).filter(([, v]) => v != null).map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`).join("&");
  return s ? `?${s}` : "";
};

export const legamiApi = {
  mappa: (o: { char_id?: number | null; come?: number | null } = {}) => request<Mappa>("GET", `/legami${q(o)}`),
  crea: (d: LegameIn) => request<Legame>("POST", "/legami", d),
  modifica: (id: number, d: Partial<LegameIn> & { version?: number }) => request<Legame>("PATCH", `/legami/${id}`, d),
  elimina: (id: number) => request<void>("DELETE", `/legami/${id}`),
  /** Immagini dei gettoni: {"png:3": data URL}. Giocatore: `char_id` del suo PG; Master in anteprima: `come`. */
  gettoni: (keys: string[], o: { char_id?: number | null; come?: number | null } = {}) =>
    request<Record<string, string>>("GET", `/legami/gettoni${q({ ...o })}${o.char_id != null || o.come != null ? "&" : "?"}keys=${encodeURIComponent(keys.join(","))}`),
  disposizione: (vista: string, pos: Posizioni) => request<void>("PUT", "/legami/disposizione", { vista, pos }),
  nuovoPng: (d: { nome: string; ruolo?: string; luogo?: string; nota?: string }) => request<Nodo>("POST", "/legami/png", d),
  nuovaPersona: (d: { char_id?: number | null; nome: string; nota?: string }) => request<Nodo>("POST", "/legami/persone", d),
  modificaPersona: (id: number, d: { nome?: string; nota?: string; npc_id?: number; scollega?: boolean; version?: number }) =>
    request<Nodo>("PATCH", `/legami/persone/${id}`, d),
  personaInPng: (id: number) => request<Nodo>("POST", `/legami/persone/${id}/png`),
  eliminaPersona: (id: number) => request<void>("DELETE", `/legami/persone/${id}`),
};

export const segretiApi = {
  crea: (d: SegretoIn) => request<Segreto>("POST", "/legami/segreti", d),
  modifica: (id: number, d: { tipo?: string | null; stesso_tipo?: boolean; nota?: string; rivelato_a?: number[]; version?: number }) =>
    request<Segreto>("PATCH", `/legami/segreti/${id}`, d),
  elimina: (id: number) => request<void>("DELETE", `/legami/segreti/${id}`),
};

/** Finestra del Master «Mappa dei legami» (/api/legami/impostazioni): i tipi di legame e un riepilogo. */
export interface TipoGestito extends TipoLegame { base: boolean; usati: number; segreti: number }
export interface Impostazioni {
  tipi: TipoGestito[];
  riepilogo: {
    legami: number; legami_giocatori: number; legami_giocatori_privati: number;
    persone_da_collegare: number; segreti: number; segreti_rivelati: number;
  };
}

const IMP = "/legami/impostazioni";
export const gestioneApi = {
  leggi: () => request<Impostazioni>("GET", IMP),
  nuovoTipo: (d: { label: string; tono: Tono }) => request<Impostazioni>("POST", `${IMP}/tipi`, d),
  modificaTipo: (key: string, d: { label?: string; tono?: Tono; nascosto?: boolean; sposta?: -1 | 1 }) =>
    request<Impostazioni>("PATCH", `${IMP}/tipi/${encodeURIComponent(key)}`, d),
  eliminaTipo: (key: string, spostaIn?: string) =>
    request<Impostazioni>("DELETE", `${IMP}/tipi/${encodeURIComponent(key)}${spostaIn ? `?sposta_in=${encodeURIComponent(spostaIn)}` : ""}`),
};
