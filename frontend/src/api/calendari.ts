// I calendari (D380; /api/calendari): come si legge l'orologio della campagna. Le definizioni si scaricano una volta;
// le date le scrive lib/calendario.ts, gemella di app/calendari.py.
import { request } from "./client";
import type { Calendario, DataCalendario } from "../lib/calendario";

export type CalendarioApi = Calendario & { descrizione: string | null; archiviato: boolean; principale: boolean;
  apertura: DataCalendario };

/** La data dell'apertura dell'MMO scritta dal Master: il mese è l'ordine (da 0), il giorno del mese da 1. */
export interface InizioIn { anno: number; mese: number; giorno: number; ora: number; minuto: number }

export interface CalendarioIn {
  nome?: string; descrizione?: string | null; principale?: boolean; archiviato?: boolean;
  rapporto?: { num: number; den: number }; inizio?: InizioIn;
  mesi?: { id?: number; nome: string; giorni: number }[];
  settimana?: { id?: number; nome: string }[]; settimana_apertura?: number | null;
  ere?: { id?: number; nome: string; dall_anno: number; all_anno: number | null }[];
}

export const calendariApi = {
  elenco: (archiviati = false) => request<CalendarioApi[]>("GET", `/calendari${archiviati ? "?archiviati=true" : ""}`),
  crea: (dati: CalendarioIn) => request<CalendarioApi>("POST", "/calendari", dati),
  modifica: (id: number, dati: CalendarioIn) => request<CalendarioApi>("PATCH", `/calendari/${id}`, dati),
};
