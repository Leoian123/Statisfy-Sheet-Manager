// I famigli (D344–D350, `/api/famigli`): esemplari di una specie del bestiario legati a un PG. Il giocatore legge
// i pet del suo PG; il Master lega, corregge (D347), dà esperienza, dà e toglie abilità sue (D346), scioglie.
// Ogni risposta è la forma di `famigli` della scheda.
import { request } from "./client";
import type { Famigli } from "./types";

const F = "/famigli/pg";

export interface LegaCorpo { specie_id: number; nome?: string | null; livello?: number | null; descrizione?: string | null; oltre_il_limite?: boolean }
/** `viva` (D375, solo il Master): un pet morto resta legato; true lo riporta in vita (con 1 HP se ne aveva 0). */
export interface RettificaCorpo { nome?: string | null; descrizione?: string | null; livello?: number; exp_pct?: number; viva?: boolean }
export type RispostaFamigli = Famigli & { id?: number; esito?: { livello: number; exp_pct: number; saliti: number } };

export const famigliApi = {
  di: (pg: number) => request<Famigli>("GET", `${F}/${pg}`),
  lega: (pg: number, b: LegaCorpo) => request<RispostaFamigli>("POST", `${F}/${pg}`, b),
  rettifica: (pg: number, e: number, b: RettificaCorpo) => request<RispostaFamigli>("PATCH", `${F}/${pg}/${e}`, b),
  exp: (pg: number, e: number, pct: number) => request<RispostaFamigli>("POST", `${F}/${pg}/${e}/exp`, { pct }),
  sciogli: (pg: number, e: number) => request<RispostaFamigli>("DELETE", `${F}/${pg}/${e}`),
  daiAbilita: (pg: number, e: number, b: { abilita_id: number; grado?: number; pct?: number }) =>
    request<RispostaFamigli>("POST", `${F}/${pg}/${e}/abilita`, b),
  togliAbilita: (pg: number, e: number, istanza: number) => request<RispostaFamigli>("DELETE", `${F}/${pg}/${e}/abilita/${istanza}`),
};
