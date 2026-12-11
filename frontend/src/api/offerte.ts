// L'offerta come pezzo (D500, `/api/offerte`): chi offre (un PG o un PNG) dà e chiede oggetti per definizione e
// quantità, e il Master può aggiungere una missione da prendere. Per un PNG decide il Master.
import type { TipoPortatore } from "../lib/portatori";
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

const enc = encodeURIComponent;
const O = "/offerte";

export type TipoParte = TipoPortatore;
export interface Parte { tipo: TipoParte; id: number; nome?: string }
export type Lato = Risposte["Lato"];
export type VoceOfferta = Risposte["VoceOfferta"];
export type StatoOfferta = Risposte["StatoOfferta"];
export type Offerta = Risposte["Offerta"];
export type DestinatariOfferta = Risposte["DestinatariOfferta"];
export interface OffertaCorpo { da: Parte; a: Parte; voci: VoceOfferta[]; missione_id?: number | null; nota?: string }

export const offerteApi = {
  elenco: (pgId?: number | null) => request<Offerta[]>("GET", pgId != null ? `${O}?pg_id=${enc(pgId)}` : O),
  destinatari: (pgId?: number | null) => request<DestinatariOfferta>("GET", pgId != null ? `${O}/destinatari?pg_id=${enc(pgId)}` : `${O}/destinatari`),
  crea: (b: OffertaCorpo) => request<Offerta>("POST", O, b),
  decidi: (id: number, esito: "accetta" | "rifiuta" | "ritira") => request<Risposte["OfferteNuovoEsito"]>("POST", `${O}/${enc(id)}`, { esito }),
};
