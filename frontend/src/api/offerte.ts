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
/** D683: un'opera che chi accetta può dare al posto di ciò che gli è chiesto, e quelle passate così */
export type OperaAlPosto = Risposte["OperaAlPosto"];
export type DataAlPosto = Risposte["DataAlPosto"];
export type StatoOfferta = Risposte["StatoOfferta"];
export type Offerta = Risposte["Offerta"];
export type DestinatariOfferta = Risposte["DestinatariOfferta"];
export type DonoOfferta = Risposte["DonoOfferta"];
/** D554: una voce del catalogo che non è un oggetto, per id; `durata_s` per uno status */
export interface DonoCorpo { voce_id: number; durata_s?: number | null; /** D724: ciò che si sa del materiale, non il materiale */ sapere?: boolean }
/** D605: il ritocco del Master al valore di mercato, con il suo motivo */
export interface RitoccoCorpo { tipo?: string; valore: number; motivo: string }
export interface OffertaCorpo {
  da: Parte; a: Parte; voci: VoceOfferta[]; doni?: DonoCorpo[]; missione_id?: number | null; nota?: string;
  /** D619: l'offerta al prezzo. Il luogo e il ritocco li scrive solo il Master */
  al_prezzo?: boolean; luogo_id?: number | null; ritocco?: RitoccoCorpo | null; prezzo_visto?: number | null; resto_mancante_accettato?: boolean;
}
export type AnteprimaScambio = Risposte["AnteprimaScambio"];
export type RigaPrezzo = Risposte["RigaPrezzo"];
export interface MonetaCorpo { oggetto_id: number; quantita: number }
/** D683: una copia scelta da chi accetta, per una voce che l'offerta gli chiede */
export interface CopiaOffertaCorpo { voce_id: number; istanza_id: number; quantita: number }
/** D619: ciò che chi accetta un'offerta al prezzo aggiunge: il prezzo che ha visto, le monete che sceglie, la conferma del resto */
export interface AccettaCorpo { prezzo_visto?: number | null; monete?: MonetaCorpo[] | null; resto_mancante_accettato?: boolean; copie?: CopiaOffertaCorpo[] }
/** gli esiti di una decisione (D554: anche «rimanda»), come li vuole la rotta */
export type EsitoOfferta = "accetta" | "rifiuta" | "rimanda" | "ritira";

export const offerteApi = {
  elenco: (pgId?: number | null) => request<Offerta[]>("GET", pgId != null ? `${O}?pg_id=${enc(pgId)}` : O),
  destinatari: (pgId?: number | null) => request<DestinatariOfferta>("GET", pgId != null ? `${O}/destinatari?pg_id=${enc(pgId)}` : `${O}/destinatari`),
  crea: (b: OffertaCorpo) => request<Offerta>("POST", O, b),
  decidi: (id: number, esito: EsitoOfferta, altro: AccettaCorpo = {}) => request<Risposte["OfferteNuovoEsito"]>("POST", `${O}/${enc(id)}`, { esito, ...altro }),
  /** D619: che cosa succederebbe facendo questa offerta al prezzo e accettandola; non scrive nulla */
  anteprima: (b: OffertaCorpo) => request<AnteprimaScambio>("POST", `${O}/anteprima`, b),
  anteprimaDi: (id: number, b: { monete?: MonetaCorpo[] | null; prezzo_visto?: number | null; copie?: CopiaOffertaCorpo[] } = {}) => request<AnteprimaScambio>("POST", `${O}/${enc(id)}/anteprima`, b),
  /** D619: chi ha offerto rivede il prezzo: quello di adesso diventa quello visto */
  rivedi: (id: number, resto_mancante_accettato?: boolean) => request<AnteprimaScambio>("POST", `${O}/${enc(id)}/prezzo`, resto_mancante_accettato == null ? {} : { resto_mancante_accettato }),
};
