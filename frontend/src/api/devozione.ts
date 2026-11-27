// La devozione (D137), solo Master. Il dio è una fonte come una classe: ciò che dà (le statistiche e le concessioni,
// vincolate o no) si scrive nell'editor degli dei (Mondo → Magia → Dei e domini). Il Master rende un PG o un PNG
// devoto di un dio, anche di più dei, e gli toglie la devozione, come gli dà e gli toglie un titolo. Finché è devoto
// riceve ciò che il dio concede, con le regole di ogni concessione. I numeri li calcola solo il server.
import { request } from "./client";
import type { Concessione, StatisticaFonte } from "./titoli";
import type { Character, Npc } from "./types";

/** Un dio di cui il portatore è devoto, come lo mostrano la scheda e la schermata del PNG (letto adesso dal catalogo). */
export interface Devozione {
  id: number; dio_id: number; nome: string; epiteto: string; dominio: string; archiviato: boolean; acquisito_at: string;
  statistiche: StatisticaFonte[]; concessioni: Concessione[];
}
export interface EsitoDevozionePg { character: Character; note: string[] }
export interface EsitoDevozionePng { npc: Npc; note: string[] }

export const devozioneApi = {
  daiPg: (charId: number, dioId: number) => request<EsitoDevozionePg>("POST", `/devozione/pg/${charId}`, { dio_id: dioId }),
  togliPg: (charId: number, dioId: number) => request<EsitoDevozionePg>("DELETE", `/devozione/pg/${charId}/${dioId}`),
  daiPng: (npcId: number, dioId: number) => request<EsitoDevozionePng>("POST", `/devozione/png/${npcId}`, { dio_id: dioId }),
  togliPng: (npcId: number, dioId: number) => request<EsitoDevozionePng>("DELETE", `/devozione/png/${npcId}/${dioId}`),
};
