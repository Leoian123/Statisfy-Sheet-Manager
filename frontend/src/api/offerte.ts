// L'offerta come pezzo (D500, `/api/offerte`): chi offre (un PG o un PNG) dà e chiede oggetti per definizione e
// quantità, e il Master può aggiungere una missione da prendere. Per un PNG decide il Master.
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";

const enc = encodeURIComponent;
const O = "/offerte";

export type TipoParte = TipoPortatore;
export interface Parte { tipo: TipoParte; id: number; nome?: string }
export type Lato = "dai" | "chiedi";
export interface VoceOfferta { id?: number; lato: Lato; oggetto_id: number; nome?: string; quantita: number; dal_catalogo?: boolean; valore?: number | null }
export type StatoOfferta = "aperta" | "accettata" | "rifiutata" | "ritirata";
export interface Offerta {
  id: number; da: Required<Parte>; a: Required<Parte>; voci: VoceOfferta[]; missione: { id: number; titolo: string } | null;
  nota: string; stato: StatoOfferta; creata_at: string; decisa_at: string | null; partecipazione_id: number | null;
  /** ciò che chi legge può fare adesso: accettare o rifiutare (per il destinatario), ritirare (per chi offre) */
  puoi: { decidere: boolean; ritirare: boolean };
}
export interface Destinatari { pg: { id: number; nome: string }[]; npc: { id: number; nome: string }[]; valute: { id: number; nome: string; valore: number | null }[] }
export interface OffertaCorpo { da: Parte; a: Parte; voci: VoceOfferta[]; missione_id?: number | null; nota?: string }

export const offerteApi = {
  elenco: (pgId?: number | null) => request<Offerta[]>("GET", pgId != null ? `${O}?pg_id=${enc(pgId)}` : O),
  destinatari: (pgId?: number | null) => request<Destinatari>("GET", pgId != null ? `${O}/destinatari?pg_id=${enc(pgId)}` : `${O}/destinatari`),
  crea: (b: OffertaCorpo) => request<Offerta>("POST", O, b),
  decidi: (id: number, esito: "accetta" | "rifiuta" | "ritira") => request<Offerta & { note: string[] }>("POST", `${O}/${enc(id)}`, { esito }),
};
