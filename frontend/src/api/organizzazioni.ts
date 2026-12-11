// Le organizzazioni del Master (D329–D332, `/api/organizzazioni`, tutto `require_master`): i tipi con i loro flag e
// requisiti, le organizzazioni (regni, party, associazioni, gilde, casati), i ranghi e i membri. Tutto per id; le
// regole (esclusiva, numeri, requisiti, capo, seggio) le applica solo il server. I pezzi del regno (seggi,
// possedimenti, relazioni) restano nelle rotte `/api/regni`. Le viste del giocatore hanno il loro client.
import type { TipoPortatore } from "../lib/portatori";
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

/** D515: le consegne delle fonti del mondo che il cambio ha portato («Marta riceve «Trattare»»). */
export type Consegne = { note: string[] };

const enc = encodeURIComponent;
const O = "/organizzazioni";

export type FlagTipo = Risposte["FlagTipo"];
export type GenereRequisito = Risposte["GenereRequisito"];
export type Requisito = Risposte["Requisito"];
/** Come si manda un requisito: la voce per id, o il livello minimo. */
export interface RequisitoIn { genere: GenereRequisito; voce_id?: number | null; livello?: number | null }

export type TipoOrg = Risposte["TipoOrg"];
export type TipoBreve = Risposte["TipoBreve"];
export type OrgBreve = Risposte["OrgBreve"];
export type Rango = Risposte["Rango"];
export type MembroOrg = Risposte["MembroOrg"];
export type Organizzazione = Risposte["Organizzazione"];

export interface TipoCorpo { nome?: string; descrizione?: string | null; flag?: FlagTipo[]; archiviato?: boolean }
export interface OrgCorpo {
  nome?: string; tipo_id?: number; descrizione?: string | null; max_membri?: number | null; esclusiva?: boolean; archiviata?: boolean;
  /** D508 */
  sede_id?: number | null; nel_regno_id?: number | null;
}
export interface RangoCorpo { nome?: string; ordine?: number; max_membri?: number | null; capo?: boolean; seggio_id?: number | null; guida?: boolean }
export interface MembroCorpo { tipo: TipoPortatore; id: number; rango_id?: number | null; forza?: boolean }

export const organizzazioniApi = {
  elenco: () => request<Risposte["OrganizzazioniEsito"]>("GET", O),
  dettaglio: (id: number) => request<Organizzazione>("GET", `${O}/${enc(id)}`),
  crea: (b: OrgCorpo & { nome: string; tipo_id: number }) => request<Organizzazione>("POST", O, b),
  modifica: (id: number, b: OrgCorpo) => request<Organizzazione>("PATCH", `${O}/${enc(id)}`, b),
  requisiti: (id: number, righe: RequisitoIn[]) => request<Organizzazione>("PUT", `${O}/${enc(id)}/requisiti`, righe),
  // i tipi
  tipi: () => request<TipoOrg[]>("GET", `${O}/tipi`),
  creaTipo: (b: TipoCorpo & { nome: string }) => request<TipoOrg>("POST", `${O}/tipi`, b),
  modificaTipo: (id: number, b: TipoCorpo) => request<TipoOrg>("PATCH", `${O}/tipi/${enc(id)}`, b),
  requisitiTipo: (id: number, righe: RequisitoIn[]) => request<Requisito[]>("PUT", `${O}/tipi/${enc(id)}/requisiti`, righe),
  // i membri (D330, D331)
  entra: (id: number, b: MembroCorpo) => request<Organizzazione & Consegne>("POST", `${O}/${enc(id)}/membri`, b),
  /** D495: lo stesso rango a più membri; tutto o niente, un evento nella storia. */
  membriInBlocco: (id: number, membri: { tipo: TipoPortatore; id: number }[], rango_id: number | null) =>
    request<Risposte["OrganizzazioniMembriInBloccoModificaEsito"]>("PATCH", `${O}/${enc(id)}/membri/in-blocco`, { membri, rango_id }),
  rango: (id: number, b: MembroCorpo) => request<Risposte["OrganizzazioniMembriModificaEsito"]>("PATCH", `${O}/${enc(id)}/membri`, b),
  esce: (id: number, b: { tipo: TipoPortatore; id: number }) => request<Organizzazione & Consegne>("POST", `${O}/${enc(id)}/membri/esce`, b),
  // i ranghi (D330)
  creaRango: (id: number, b: RangoCorpo & { nome: string }) => request<Organizzazione>("POST", `${O}/${enc(id)}/ranghi`, b),
  modificaRango: (rid: number, b: RangoCorpo) => request<Organizzazione>("PATCH", `${O}/ranghi/${enc(rid)}`, b),
  eliminaRango: (rid: number) => request<Organizzazione>("DELETE", `${O}/ranghi/${enc(rid)}`),
};
