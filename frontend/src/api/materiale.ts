// Che cosa porta un materiale all'oggetto in cui finisce (D705), solo Master. Le regole stanno nel server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type RigaMateriale = Risposte["RigaMateriale"];
export type EffettoPassato = Risposte["EffettoPassato"];
export type RigheMateriale = Risposte["RigheMateriale"];

export const materialeApi = {
  di: (oggettoId: number) => request<RigheMateriale>("GET", `/catalogo/oggetti/${oggettoId}/materiale`),
  /** Le scrive tutte. */
  imposta: (oggettoId: number, righe: { cosa: string; statistica_id: number | null; abilita_id: number | null; valore: number; con_materiale_id: number | null; abilita_minimo: number | null }[]) =>
    request<RigheMateriale>("PUT", `/catalogo/oggetti/${oggettoId}/materiale`, { righe }),
  /** D724: toglie da un'opera un effetto venuto dai suoi materiali. */
  togliEffetto: (oggettoId: number, abilitaId: number) => request<RigheMateriale>("DELETE", `/catalogo/oggetti/${oggettoId}/passa/${abilitaId}`),
};
