// Le novità per il giocatore (D497): la differenza fra ciò che ha già visto di un suo PG e ciò che vede adesso.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type Novita = Risposte["Novita"];
export type NovitaRisposta = Risposte["NovitaRisposta"];

export const novitaApi = {
  /** Confronta e legge; `assorbi` rinnova ciò che il giocatore ha visto senza scrivere novità (dopo un suo gesto). */
  leggi: (pgId: number, assorbi = false) =>
    request<NovitaRisposta>("GET", `/novita?pg_id=${pgId}${assorbi ? "&assorbi=true" : ""}`),
  lette: (pgId: number, finoA?: number) =>
    request<Risposte["NovitaLetteNuovoEsito"]>("POST", "/novita/lette", { pg_id: pgId, ...(finoA != null ? { fino_a: finoA } : {}) }),
};
