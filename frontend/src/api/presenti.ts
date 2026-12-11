// I presenti dei PG, la frontiera, il fermo e i contatti (D468–D474, `/api/presenti`, solo il Master).
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";

export interface PresentePg {
  id: number; nome: string;
  /** il presente del PG, in secondi dell'orologio, e la sua data */
  ora: number; calendario: string;
  /** quanto è avanti alla frontiera (null senza frontiera) */
  scarto: number | null;
  /** il Master lo conta per la frontiera (D470); `conta` = conta davvero (un evento può escluderlo, D474) */
  in_conta: boolean; conta: boolean;
  /** porta «Fermo nel tempo» (D471) */
  fermo: boolean;
  escluso_da: { id: number; testo: string } | null;
  gruppo: { id: number; nome: string } | null;
}
export interface Contatto {
  id: number; pg: { id: number; nome: string }; presente: number;
  altro: { id: number; nome: string }; presente_altro: number; scarto: number;
  entita: { tipo: TipoPortatore | "oggetto" | "regno" | "luogo" | null; id: number | null; nome: string };
  /** D481: «lettura» se chi è indietro ha solo guardato */
  modo?: "tocco" | "lettura";
  sessione: number | null; at: string;
  scelta: "canone" | "paradosso" | "backlash" | null; fascia: string | null; status_istanza_id: number | null;
  nota: string; decisa_at: string | null;
  calendario: { presente: string; presente_altro: string };
}
export interface AvvisoEvento {
  evento: { id: number; testo: string }; inizio: number;
  avanti: { id: number; nome: string; ora: number; fermo: boolean }[];
  indietro: { id: number; nome: string; ora: number; fermo: boolean }[];
  testo: string;
}
export interface QuadroPresenti {
  orologio: { ora: number; calendario: string };
  frontiera: { ora: number; calendario: string } | null;
  scarto_massimo_s: number;
  presenti: PresentePg[];
  gruppi: { id: number; nome: string; ora: number | null; membri: number[] }[];
  eventi: { id: number; testo: string; inizio: number; durata_s: number | null; partecipanti: number[] }[];
  avvisi_eventi: AvvisoEvento[];
  contatti: Contatto[];
}
export type SceltaContatto = "canone" | "paradosso" | "backlash";

export const presentiApi = {
  quadro: () => request<QuadroPresenti>("GET", "/presenti"),
  conta: (pgId: number, inConta: boolean) => request<QuadroPresenti>("PUT", `/presenti/${pgId}/conta`, { in_conta: inConta }),
  fermo: (pgId: number, fermo: boolean) => request<QuadroPresenti>("PUT", `/presenti/${pgId}/fermo`, { fermo }),
  contatti: (tutti = false) => request<Contatto[]>("GET", `/presenti/contatti${tutti ? "?tutti=true" : ""}`),
  decidi: (id: number, scelta: SceltaContatto, fascia?: string | null, nota = "") =>
    request<Contatto>("POST", `/presenti/contatti/${id}/decisione`, { scelta, ...(scelta === "backlash" ? { fascia } : {}), nota }),
  partecipanti: (innescoId: number) => request<{ innesco_id: number; pg_ids: number[] }>("GET", `/presenti/eventi/${innescoId}/partecipanti`),
  impostaPartecipanti: (innescoId: number, pgIds: number[]) =>
    request<{ innesco_id: number; pg_ids: number[] }>("PUT", `/presenti/eventi/${innescoId}/partecipanti`, { pg_ids: pgIds }),
};
