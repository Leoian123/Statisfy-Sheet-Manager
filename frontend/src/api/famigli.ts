// I famigli (D344–D350, `/api/famigli`): esemplari di una specie del bestiario legati a un PG. Il giocatore legge
// i pet del suo PG; il Master lega, corregge (D347), dà esperienza, dà e toglie abilità sue (D346), scioglie.
// Ogni risposta è la forma di `famigli` della scheda.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Famigli } from "./types";

const F = "/famigli/pg";

export interface LegaCorpo { specie_id: number; nome?: string | null; livello?: number | null; descrizione?: string | null; oltre_il_limite?: boolean }
/** `viva` (D375, solo il Master): un pet morto resta legato; true lo riporta in vita (con 1 HP se ne aveva 0). */
export interface RettificaCorpo { nome?: string | null; descrizione?: string | null; livello?: number; exp_pct?: number; viva?: boolean; legame?: number }
export type Stalla = Risposte["Stalla"];
export type RispostaFamigli = Risposte["RispostaFamigli"];

export type EsitoEsemplare = Risposte["EsitoEsemplare"];
export type EsemplareFonti = Risposte["EsemplareFonti"];

export const famigliApi = {
  /** D522, solo Master: classi, titoli, talenti e devozioni di un esemplare. */
  fonti: (e: number) => request<EsitoEsemplare>("GET", `/famigli/fonti/${e}`),
  di: (pg: number) => request<Famigli>("GET", `${F}/${pg}`),
  lega: (pg: number, b: LegaCorpo) => request<RispostaFamigli>("POST", `${F}/${pg}`, b),
  rettifica: (pg: number, e: number, b: RettificaCorpo) => request<RispostaFamigli>("PATCH", `${F}/${pg}/${e}`, b),
  /** D711: che cosa preferisce usare in una routine; anche il giocatore per i suoi pet. */
  mosse: (pg: number, e: number, mosse: { abilita_id: number; priorita: number }[]) => request<RispostaFamigli>("PUT", `${F}/${pg}/${e}/mosse`, { mosse }),
  exp: (pg: number, e: number, pct: number) => request<RispostaFamigli>("POST", `${F}/${pg}/${e}/exp`, { pct }),
  sciogli: (pg: number, e: number) => request<RispostaFamigli>("DELETE", `${F}/${pg}/${e}`),
  daiAbilita: (pg: number, e: number, b: { abilita_id: number; grado?: number; pct?: number }) =>
    request<RispostaFamigli>("POST", `${F}/${pg}/${e}/abilita`, b),
  stalle: () => request<Risposte["FamigliStalleEsito"]>("GET", "/famigli/stalle"),
  affida: (pg: number, e: number, stalla_id: number) => request<RispostaFamigli>("POST", `${F}/${pg}/${e}/affida`, { stalla_id }),
  reclama: (pg: number, e: number, oltre_il_limite = false) =>
    request<RispostaFamigli>("POST", `${F}/${pg}/${e}/reclama`, { oltre_il_limite }),
  togliAbilita: (pg: number, e: number, istanza: number) => request<RispostaFamigli>("DELETE", `${F}/${pg}/${e}/abilita/${istanza}`),
};
