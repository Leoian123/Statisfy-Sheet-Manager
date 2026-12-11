// Le organizzazioni e la reputazione del PG per il suo giocatore (passo 2, D330, D336): `/api/organizzazioni/pg/{id}`
// (party, associazioni, casati, regni di cui è membro, con il rango) e `/api/reputazione/pg/{id}` (verso chi, la
// fascia e il numero). Il Master vede ogni PG, il giocatore i propri (404 altrimenti). Storia e inneschi restano del
// Master (ipotesi 7): le sue rotte sono in api/organizzazioni.ts e api/reputazione.ts.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

import type { Breve } from "./regni";
export type { Breve };
export type TipoOrganizzazione = Risposte["TipoOrganizzazione"];
export type MembroOrganizzazione = Risposte["MembroOrganizzazione"];
export type OrganizzazionePg = Risposte["OrganizzazionePg"];

import type { TipoBersaglio } from "./reputazione";
export type { TipoBersaglio };

export type ReputazionePg = Risposte["RigaReputazione"];

export const organizzazioniGiocatoreApi = {
  organizzazioni: (pgId: number) => request<OrganizzazionePg[]>("GET", `/organizzazioni/pg/${pgId}`),
  reputazione: (pgId: number) => request<ReputazionePg[]>("GET", `/reputazione/pg/${pgId}`),
};
