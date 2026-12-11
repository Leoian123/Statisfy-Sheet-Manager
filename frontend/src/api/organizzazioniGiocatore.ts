// Le organizzazioni e la reputazione del PG per il suo giocatore (passo 2, D330, D336): `/api/organizzazioni/pg/{id}`
// (party, associazioni, casati, regni di cui è membro, con il rango) e `/api/reputazione/pg/{id}` (verso chi, la
// fascia e il numero). Il Master vede ogni PG, il giocatore i propri (404 altrimenti). Storia e inneschi restano del
// Master (ipotesi 7): le sue rotte sono in api/organizzazioni.ts e api/reputazione.ts.
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";

export interface Breve { id: number; nome: string }
/** Il tipo dell'organizzazione con i suoi flag (D329): «viaggiano_insieme» è il party, «cittadinanza» il regno. */
export interface TipoOrganizzazione extends Breve { flag: string[] }

/** Un membro come lo vede il giocatore (scelta 4280): PG, PNG o esemplare, con il suo rango (`null` se non ne ha). */
export interface MembroOrganizzazione { tipo: TipoPortatore; id: number; nome: string; rango: Breve | null }

/** Un'organizzazione di cui il PG è membro (D330): il rango è suo, `null` se non ne ha. Scelta 4280: la descrizione,
 * il capo (chi tiene il rango di capo, `null` se nessuno) e gli altri membri dal rango più alto; `membri` è `null`
 * per i tipi con la cittadinanza (i regni hanno la loro pagina). Facoltativi: una risposta di prima non li ha. */
export interface OrganizzazionePg {
  id: number; nome: string; tipo: TipoOrganizzazione; archiviata: boolean; rango: Breve | null;
  descrizione?: string; capo?: MembroOrganizzazione | null; membri?: MembroOrganizzazione[] | null;
  /** D508: la sede, il regno a cui appartiene, i ranghi che la guidano con chi li tiene */
  sede?: Breve | null; regno?: (Breve & { nascosto?: boolean }) | null;
  guida?: { id: number; nome: string; membri: { tipo: TipoPortatore; id: number; nome: string }[] }[];
}

export type TipoBersaglio = "npc" | "dio" | "organizzazione";

/** Una reputazione del PG (D333–D336): verso chi (per id), il valore, la portata della scala, la fascia e la
 * successiva (scelta 4260). `scope` è il tipo del bersaglio come lo dice la scheda («Regno», «PNG», «Dio»…). */
export interface ReputazionePg {
  id: string;
  bersaglio: { tipo: TipoBersaglio | ""; id: number | null; nome: string };
  valore: number; portata: number; fascia: string;
  prossima_fascia: { nome: string; da: number } | null;
  scope: string;
}

export const organizzazioniGiocatoreApi = {
  organizzazioni: (pgId: number) => request<OrganizzazionePg[]>("GET", `/organizzazioni/pg/${pgId}`),
  reputazione: (pgId: number) => request<ReputazionePg[]>("GET", `/reputazione/pg/${pgId}`),
};
