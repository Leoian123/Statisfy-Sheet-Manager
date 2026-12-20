// I ricordi di un PG o di un PNG (/api/ricordi, D587): ciò che ha visto, com'era. Chi li legge lo decide il server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type Ricordo = Risposte["Ricordo"];
export interface Chi { tipo: "pg" | "npc"; id: number }
export interface Su { tipo: "pg" | "npc" | "creatura"; id: number }

export const ricordiApi = {
  di: (chi: Chi, su?: Su) =>
    request<Ricordo[]>("GET", `/ricordi?tipo=${chi.tipo}&id=${chi.id}${su ? `&su_tipo=${su.tipo}&su_id=${su.id}` : ""}`),
  togli: (id: number) => request<void>("DELETE", `/ricordi/${id}`),
};
