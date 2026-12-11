// Le strade (D510; /api/viaggi, solo Master): mezzi di viaggio e distanze fra possedimenti, in ore. Dati da leggere e
// da proporre: nessun pezzo ne dipende, e la mappa futura potrà incapsularli.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type Mezzo = Risposte["Mezzo"];
export type Distanza = Risposte["Distanza"];
export type PropostaViaggio = Risposte["PropostaViaggio"];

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
