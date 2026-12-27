// Che cosa porta un materiale all'oggetto in cui finisce (D705), solo Master. Le regole stanno nel server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type RigaMateriale = Risposte["RigaMateriale"];
export type RigheMateriale = Risposte["RigheMateriale"];

export const materialeApi = {
  di: (oggettoId: number) => request<RigheMateriale>("GET", `/catalogo/oggetti/${oggettoId}/materiale`),
  /** Le scrive tutte. */
  imposta: (oggettoId: number, righe: { cosa: string; statistica_id: number | null; valore: number }[]) =>
    request<RigheMateriale>("PUT", `/catalogo/oggetti/${oggettoId}/materiale`, { righe }),
};
