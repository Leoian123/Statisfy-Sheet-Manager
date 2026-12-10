// «Dai EXP» del Master (D502): l'EXP data in aggiunta, con l'anteprima e la conferma, come alla chiusura di uno scontro.
// L'unità è la percentuale del livello (100 = un livello intero); oltre il 100% il PG sale di livello.
import { request } from "./client";
import type { Character } from "./types";

export interface AnteprimaExp {
  quanta: number;
  livello_prima: number;
  exp_pct_prima: number;
  livello_dopo: number;
  exp_pct_dopo: number;
  livelli_guadagnati: number;
}

export interface EsitoExp extends AnteprimaExp {
  /** la riga del registro della plancia («Nome: +N% EXP · LEVEL UP → Lv X») */
  riga: string;
  scheda: Character;
}

export const expApi = {
  /** Che cosa succederebbe: non cambia nulla. */
  anteprima: (pgId: number, quanta: number) =>
    request<AnteprimaExp>("GET", `/characters/${encodeURIComponent(pgId)}/exp?quanta=${encodeURIComponent(quanta)}`),
  dai: (pgId: number, quanta: number, motivo?: string) =>
    request<EsitoExp>("POST", `/characters/${encodeURIComponent(pgId)}/exp`, { quanta, ...(motivo ? { motivo } : {}) }),
};
