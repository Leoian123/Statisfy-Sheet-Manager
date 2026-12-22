// I ricordi di un PG o di un PNG (/api/ricordi, D587): ciò che ha visto, com'era; raccontarli (D591), le notizie del
// Master (D592) e gli archivi delle organizzazioni (D593). Chi legge che cosa lo decide il server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type Ricordo = Risposte["Ricordo"];
/** D596: una cosa di cui sa solo che c'è. */
export type Esistenza = Risposte["Esistenza"];
export type Ascoltatore = Risposte["Ascoltatore"];
export type VoceArchivio = Risposte["VoceArchivio"];
export type Archivio = Risposte["ArchivioOrganizzazione"];
/** Ciò che cambia raccontando un ricordo: niente, o il nome, il testo, il giorno. */
export interface Cambio { nome?: string; testo?: string; ora?: number }
export interface Notizia extends Omit<Cambio, "nome"> {
  a: { tipo: string; id: number }; dato: { tipo: string; id: number }; campo?: string; grado?: number; da?: { tipo: string; id: number };
}
export interface Chi { tipo: "pg" | "npc"; id: number }
export interface Su { tipo: "pg" | "npc" | "creatura"; id: number }

const solo = (x: { tipo: string; id: number }) => ({ tipo: x.tipo, id: x.id });

export const ricordiApi = {
  di: (chi: Chi, su?: Su) =>
    request<Ricordo[]>("GET", `/ricordi?tipo=${chi.tipo}&id=${chi.id}${su ? `&su_tipo=${su.tipo}&su_id=${su.id}` : ""}`),
  togli: (id: number) => request<void>("DELETE", `/ricordi/${id}`),
  esistenze: (chi: Chi) => request<Esistenza[]>("GET", `/ricordi/esistenze?tipo=${chi.tipo}&id=${chi.id}`),
  ascoltatori: (chi: Chi) => request<Ascoltatore[]>("GET", `/ricordi/ascoltatori?tipo=${chi.tipo}&id=${chi.id}`),
  racconta: (id: number, da: Chi, a: Ascoltatore, cambio: Cambio) =>
    request<void>("POST", `/ricordi/${id}/racconta`, { da: solo(da), a: solo(a), ...cambio }),
  notizia: (n: Notizia) =>
    request<void>("POST", "/ricordi/notizie", { ...n, a: solo(n.a), dato: solo(n.dato), da: n.da ? solo(n.da) : undefined }),
  /** Come lo scorre il PG; senza PG, il Master lo legge tutto. */
  archivio: (org: number, pg?: number) => request<Archivio>("GET", `/ricordi/archivi/${org}${pg != null ? `?tipo=pg&chi=${pg}` : ""}`),
  leggi: (org: number, pg: number, voci: number[]) =>
    request<Archivio>("POST", `/ricordi/archivi/${org}/leggi`, { chi: { tipo: "pg", id: pg }, voci }),
};
