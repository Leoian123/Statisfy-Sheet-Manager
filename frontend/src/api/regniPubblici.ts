// I regni per ogni utente (passo 2 dei regni, D289–D326): ciò che un giocatore sa dei regni (`/api/regni/pubblici`,
// D308) e il suo PG con i regni (`/api/regni/pg/{id}`: cittadinanza, possedimenti, dominio). Chi vede cosa lo decide
// il server; le rotte del Master sono in api/regni.ts.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

import type { Breve, Posizione } from "./regni";
export type { Breve, Posizione };
export type ChiPubblico = Risposte["ChiPubblico"];
export interface Quota { nome: string; quota: number }

export type RelazionePubblica = Risposte["RelazionePubblica"];
export type RegnoPubblico = Risposte["RegnoPubblico"];
export type MisuraRegno = Risposte["MisuraRegno"];
export type PossedimentoPg = Risposte["PossedimentoPg"];
export type VassalloPg = Risposte["VassalloPg"];
export type DominioPg = Risposte["DominioPg"];
export type MissioneRegno = Risposte["MissioneRegno"];
export type PgRegni = Risposte["PgRegni"];

export const regniPubbliciApi = {
  /** `pgId` = il PG con cui si guarda (D371, D373: le relazioni che conosce lui); senza, il primo PG del giocatore */
  elenco: (pgId?: number | null) => request<RegnoPubblico[]>("GET", pgId != null ? `/regni/pubblici?pg_id=${pgId}` : "/regni/pubblici"),
  uno: (id: number, pgId?: number | null) => request<RegnoPubblico>("GET", `/regni/pubblici/${id}${pgId != null ? `?pg_id=${pgId}` : ""}`),
  delPg: (charId: number) => request<PgRegni>("GET", `/regni/pg/${charId}`),
};
