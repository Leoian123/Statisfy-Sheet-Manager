// «Dai EXP» del Master (D502): l'EXP data in aggiunta, con l'anteprima e la conferma, come alla chiusura di uno scontro.
// L'unità è la percentuale del livello (100 = un livello intero); oltre il 100% il PG sale di livello.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type AnteprimaExp = Risposte["AnteprimaExp"];
export type EsitoExp = Risposte["EsitoExp"];

export const expApi = {
  /** Che cosa succederebbe: non cambia nulla. */
  anteprima: (pgId: number, quanta: number) =>
    request<AnteprimaExp>("GET", `/characters/${encodeURIComponent(pgId)}/exp?quanta=${encodeURIComponent(quanta)}`),
  dai: (pgId: number, quanta: number, motivo?: string) =>
    request<EsitoExp>("POST", `/characters/${encodeURIComponent(pgId)}/exp`, { quanta, ...(motivo ? { motivo } : {}) }),
};
