// API della mappa dei legami (/api/legami) e dei suoi segreti (/api/legami/segreti, solo Master).
// Chi vede cosa lo decide il server: qui solo tipi e chiamate.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type Tono = Risposte["Tono"];
export type Visibilita = Risposte["Visibilita"];
export type TipoNodo = Risposte["TipoNodo"];
export type TipoLegame = Risposte["TipoLegame"];
export type Nodo = Risposte["Nodo"];
export type Segreto = Risposte["Segreto"];
export type Legame = Risposte["Legame"];
export type Scelta = Risposte["Scelta"];
export type Posizioni = Risposte["Posizioni"];
export type Mappa = Risposte["Mappa"];

export interface LegameIn {
  char_id?: number | null;
  da: string;
  a: string;
  tipo_id: number;
  nota: string;
  reciproco: boolean;
  /** Solo Master: i giocatori non scelgono chi vede i loro legami. */
  visibilita?: Visibilita;
  visibile_a?: number[];
}

export interface SegretoIn { legame_id: number; tipo_id: number | null; nota: string; rivelato_a: number[] }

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
  modifica: (id: number, d: { tipo_id?: number | null; stesso_tipo?: boolean; nota?: string; rivelato_a?: number[]; version?: number }) =>
    request<Segreto>("PATCH", `/legami/segreti/${id}`, d),
  elimina: (id: number) => request<void>("DELETE", `/legami/segreti/${id}`),
};

/** D586: chi ha incontrato un PNG (solo Master). Ogni chiamata ritorna l'elenco aggiornato del PNG. */
export type IncontroPng = Risposte["IncontroPng"];
export const incontriApi = {
  di: (npcId: number) => request<IncontroPng[]>("GET", `/legami/incontri?npc_id=${npcId}`),
  presenta: (npcId: number, pg: number[]) => request<IncontroPng[]>("POST", "/legami/incontri", { npc_id: npcId, pg }),
  togli: (id: number) => request<IncontroPng[]>("DELETE", `/legami/incontri/${id}`),
};

export type TipoGestito = Risposte["TipoGestito"];
export type Impostazioni = Risposte["Impostazioni"];

const IMP = "/legami/impostazioni";
export const gestioneApi = {
  leggi: () => request<Impostazioni>("GET", IMP),
  nuovoTipo: (d: { nome: string; tono: Tono }) => request<Impostazioni>("POST", `${IMP}/tipi`, d),
  modificaTipo: (id: number, d: { nome?: string; tono?: Tono; archiviata?: boolean; sposta?: -1 | 1 }) =>
    request<Impostazioni>("PATCH", `${IMP}/tipi/${id}`, d),
  /** Toglie un tipo: la voce si archivia; se è in uso, i suoi legami passano a `spostaIn`. */
  eliminaTipo: (id: number, spostaIn?: number) =>
    request<Impostazioni>("DELETE", `${IMP}/tipi/${id}${spostaIn != null ? `?sposta_in=${spostaIn}` : ""}`),
};
