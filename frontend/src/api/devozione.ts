// La devozione (D137), solo Master. Il dio è una fonte come una classe: ciò che dà (le statistiche e le concessioni,
// vincolate o no) si scrive nell'editor degli dei (Mondo → Magia → Dei e domini). Il Master rende un PG o un PNG
// devoto di un dio, anche di più dei, e gli toglie la devozione, come gli dà e gli toglie un titolo. Finché è devoto
// riceve ciò che il dio concede, con le regole di ogni concessione. I numeri li calcola solo il server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type Devozione = Risposte["Devozione"];
export type EsitoDevozionePg = Risposte["EsitoDevozionePg"];
export type EsitoDevozionePng = Risposte["EsitoDevozionePng"];

export const devozioneApi = {
  daiPg: (charId: number, dioId: number) => request<EsitoDevozionePg>("POST", `/devozione/pg/${charId}`, { dio_id: dioId }),
  togliPg: (charId: number, dioId: number) => request<EsitoDevozionePg>("DELETE", `/devozione/pg/${charId}/${dioId}`),
  daiPng: (npcId: number, dioId: number) => request<EsitoDevozionePng>("POST", `/devozione/png/${npcId}`, { dio_id: dioId }),
  /** D522: anche un esemplare di creatura */
  daiEsemplare: (e: number, dioId: number) => request<Risposte["EsitoEsemplare"]>("POST", `/devozione/creatura/${e}`, { dio_id: dioId }),
  togliEsemplare: (e: number, dioId: number) => request<Risposte["EsitoEsemplare"]>("DELETE", `/devozione/creatura/${e}/${dioId}`),
  togliPng: (npcId: number, dioId: number) => request<EsitoDevozionePng>("DELETE", `/devozione/png/${npcId}/${dioId}`),
};
