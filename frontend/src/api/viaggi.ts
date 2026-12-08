// Le strade (D510; /api/viaggi, solo Master): mezzi di viaggio e distanze fra possedimenti, in ore. Dati da leggere e
// da proporre: nessun pezzo ne dipende, e la mappa futura potrà incapsularli.
import { request } from "./client";

export interface Mezzo { id: number; nome: string; distanze?: number }
export interface Distanza {
  id: number; da: { id: number; nome: string }; a: { id: number; nome: string }; mezzo: { id: number; nome: string };
  ore: number; nota: string;
  /** le ore del ritorno: quelle della riga del ritorno se è scritta, altrimenti le stesse */
  ritorno: number; ritorno_scritto: boolean;
}
export interface PropostaViaggio {
  da: { id: number; nome: string }; a: { id: number; nome: string }; mezzo: { id: number; nome: string };
  /** vuote se la distanza non è scritta; `diretta` falso = vale la riga del verso opposto */
  ore: number | null; secondi: number | null; diretta: boolean | null;
}

const R = "/viaggi";
export const viaggiApi = {
  mezzi: () => request<Mezzo[]>("GET", `${R}/mezzi`),
  creaMezzo: (nome: string) => request<Mezzo>("POST", `${R}/mezzi`, { nome }),
  rinominaMezzo: (id: number, nome: string) => request<Mezzo>("PATCH", `${R}/mezzi/${id}`, { nome }),
  eliminaMezzo: (id: number) => request<void>("DELETE", `${R}/mezzi/${id}`),
  distanze: (possedimentoId?: number) => request<Distanza[]>("GET", `${R}/distanze${possedimentoId != null ? `?possedimento_id=${possedimentoId}` : ""}`),
  scrivi: (b: { da_id: number; a_id: number; mezzo_id: number; ore: number; nota?: string }) => request<Distanza>("PUT", `${R}/distanze`, b),
  elimina: (id: number) => request<void>("DELETE", `${R}/distanze/${id}`),
  proposta: (daId: number, aId: number, mezzoId: number) =>
    request<PropostaViaggio>("GET", `${R}/proposta?da_id=${daId}&a_id=${aId}&mezzo_id=${mezzoId}`),
};
