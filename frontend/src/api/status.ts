// Status addosso ai portatori (/api/status, solo Master): il Master dà, toglie e modifica uno status su un PG, un PNG
// o l'esemplare di una creatura, in qualunque momento. Lo status si sceglie dal catalogo; le regole (stack, soglia,
// combinazioni) le applica solo il server. Gli status di un PG arrivano anche con la sua scheda (`Character.status`).
import { request } from "./client";
import type { StatusAddosso } from "./types";

export type { StatusAddosso };
/** Definizione di uno status nel catalogo (ciò che serve per sceglierlo). */
export interface StatusDef {
  id: number; nome: string; descrizione: string | null; polarita: "buono" | "cattivo";
  durata_suggerita_s: number | null; stack_max: number | null; archiviata: boolean;
}
export type TipoPortatore = "pg" | "npc" | "creatura";
export interface Addosso {
  portatore: { nome: string; pg_id?: number; npc_id?: number; creatura_id?: number };
  status: StatusAddosso[];
  /** secondi di un turno di scontro */
  turno_secondi: number;
  /** cosa è successo applicando (anche «è rivelato: niente invisibilità») */
  registro?: string[];
  /** richieste di combinazione aperte da questa applicazione */
  richieste?: number[];
}
/** `visibile: false` = il giocatore non lo vede; lo status agisce comunque. */
export interface ApplicaStatus {
  status: number; durata_s?: number; perenne?: boolean; stack?: number; valore?: number; visibile?: boolean;
  /** D89: lo status limita un'abilità del personaggio a un grado usabile, finché dura */
  blocco?: { abilita_id: number; grado: number; rami?: number };
}
export interface ModificaStatus { durata_s?: number; perenne?: boolean; stack?: number; valore?: number; visibile?: boolean }

export const statusApi = {
  catalogo: () => request<{ status: StatusDef[] }>("GET", "/status"),
  addosso: (tipo: TipoPortatore, id: number) => request<Addosso>("GET", `/status/portatori/${tipo}/${id}`),
  applica: (tipo: TipoPortatore, id: number, body: ApplicaStatus) => request<Addosso>("POST", `/status/portatori/${tipo}/${id}`, body),
  modifica: (istanza: number, body: ModificaStatus) => request<Addosso>("PATCH", `/status/istanze/${istanza}`, body),
  rimuovi: (istanza: number) => request<Addosso>("DELETE", `/status/istanze/${istanza}`),
};

/** «18 secondi» come li dice il tavolo: in turni finché sono pochi, poi in minuti, ore, giorni. */
export function durataStatus(durataS: number | null, turnoSecondi = 6): string {
  if (durataS == null) return "finché non viene rimosso";
  const turni = Math.ceil(durataS / turnoSecondi);
  if (durataS < 120) return `${turni} ${turni === 1 ? "turno" : "turni"}`;
  if (durataS < 7200) return `${Math.round(durataS / 60)} min`;
  if (durataS < 172800) return `${Math.round(durataS / 360) / 10} ore`.replace(".", ",");
  return `${Math.round(durataS / 8640) / 10} giorni`.replace(".", ",");
}
