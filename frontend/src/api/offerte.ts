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
export type DonoOfferta = Risposte["DonoOfferta"];
/** D554: una voce del catalogo che non è un oggetto, per id; `durata_s` per uno status */
export interface DonoCorpo { voce_id: number; durata_s?: number | null }
export interface OffertaCorpo { da: Parte; a: Parte; voci: VoceOfferta[]; doni?: DonoCorpo[]; missione_id?: number | null; nota?: string }
/** gli esiti di una decisione (D554: anche «rimanda»), come li vuole la rotta */
export type EsitoOfferta = "accetta" | "rifiuta" | "rimanda" | "ritira";

export const offerteApi = {
  elenco: (pgId?: number | null) => request<Offerta[]>("GET", pgId != null ? `${O}?pg_id=${enc(pgId)}` : O),
  destinatari: (pgId?: number | null) => request<DestinatariOfferta>("GET", pgId != null ? `${O}/destinatari?pg_id=${enc(pgId)}` : `${O}/destinatari`),
  crea: (b: OffertaCorpo) => request<Offerta>("POST", O, b),
  decidi: (id: number, esito: EsitoOfferta) => request<Risposte["OfferteNuovoEsito"]>("POST", `${O}/${enc(id)}`, { esito }),
};
