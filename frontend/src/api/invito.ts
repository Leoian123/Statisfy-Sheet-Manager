// Rotte pubbliche dell'invito (D487): chi apre il link, senza essere entrato, crea il suo account da giocatore.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { LoginResponse } from "./types";

export type InvitoInfo = Risposte["InvitoInfo"];
export interface UsoInvito { username: string; password: string; display_name?: string }

const enc = encodeURIComponent;

export const invitoApi = {
  info: (segreto: string) => request<InvitoInfo>("GET", `/auth/invito/${enc(segreto)}`),
  usa: (segreto: string, dati: UsoInvito) => request<LoginResponse>("POST", `/auth/invito/${enc(segreto)}`, dati),
};
