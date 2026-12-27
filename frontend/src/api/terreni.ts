// I terreni di caccia (D707, `/api/terreni`): da dove nascono i mostri di una zona.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type TerrenoCaccia = Risposte["TerrenoCaccia"];
export interface CorpoTerreno {
  nome: string; descrizione: string; posizione: { piano_id: number; x: number; y: number } | null;
  specie: { specie_id: number; livello_da: number; livello_a: number; ogni_s: number; branco: { specie_id: number; da: number; a: number }[] }[];
}

export const terreniApi = {
  /** Tutti: solo il Master. */
  tutti: () => request<TerrenoCaccia[]>("GET", "/terreni"),
  /** Quelli che il PG conosce. */
  delPg: (pgId: number) => request<TerrenoCaccia[]>("GET", `/terreni/pg/${pgId}`),
  crea: (b: CorpoTerreno) => request<TerrenoCaccia>("POST", "/terreni", b),
  modifica: (id: number, b: Partial<CorpoTerreno>) => request<TerrenoCaccia>("PATCH", `/terreni/${id}`, b),
  /** 409 se una routine caccia lì. */
  elimina: (id: number) => request<void>("DELETE", `/terreni/${id}`),
};
