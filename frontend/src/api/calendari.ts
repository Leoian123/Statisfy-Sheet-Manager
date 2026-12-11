// I calendari (D380; /api/calendari): come si legge l'orologio della campagna. Le definizioni si scaricano una volta;
// le date le scrive lib/calendario.ts, gemella di app/calendari.py.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type CalendarioApi = Risposte["CalendarioApi"];

/** La data dell'apertura dell'MMO scritta dal Master: il mese è l'ordine (da 0), il giorno del mese da 1. */
export interface InizioIn { anno: number; mese: number; giorno: number; ora: number; minuto: number }

export interface CalendarioIn {
  nome?: string; descrizione?: string | null; principale?: boolean; archiviato?: boolean;
  rapporto?: { num: number; den: number }; inizio?: InizioIn;
  mesi?: { id?: number; nome: string; giorni: number }[];
  settimana?: { id?: number; nome: string }[]; settimana_apertura?: number | null;
  ere?: { id?: number; nome: string; dall_anno: number; all_anno: number | null }[];
  /** D510: le lune, facoltative */
  lune?: LunaIn[];
}

/** D510: una luna. `fase_zero` = la frazione del ciclo all'ora zero dell'orologio (0 nuova, 0,5 piena); `fasi` vuote =
 *  quelle di partenza. */
export interface LunaIn { id?: number; nome: string; ciclo_giorni: number; fase_zero: number; fasi?: string[] | null }
export type Luna = Risposte["Luna"];
export type LunaAllOra = Risposte["LunaAllOra"];

export const calendariApi = {
  elenco: (archiviati = false) => request<CalendarioApi[]>("GET", `/calendari${archiviati ? "?archiviati=true" : ""}`),
  crea: (dati: CalendarioIn) => request<CalendarioApi>("POST", "/calendari", dati),
  modifica: (id: number, dati: CalendarioIn) => request<CalendarioApi>("PATCH", `/calendari/${id}`, dati),
  /** D510: le lune all'ora `ora` (vuota: l'orologio adesso) */
  luna: (ora?: number) => request<Risposte["CalendariLunaEsito"]>("GET", `/calendari/luna${ora != null ? `?ora=${Math.max(0, Math.trunc(ora))}` : ""}`),
};
