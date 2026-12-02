// La reputazione per il Master (D333–D336, `/api/reputazione`): scale e fasce per tipo di bersaglio, le righe di un
// PG con la rettifica, la rimozione e la storia, gli inneschi con la loro registrazione. Il bersaglio è sempre
// {tipo, id}: un PNG, un dio (l'id della sua voce) o un'organizzazione. La fascia la calcola il server dal valore.
import { request } from "./client";

const enc = encodeURIComponent;
const R = "/reputazione";

export type TipoBersaglio = "npc" | "dio" | "organizzazione";
export type BersaglioScala = "png" | "dio" | "organizzazione";
export interface Bersaglio { tipo: TipoBersaglio; id: number }
export interface BersaglioNome { tipo: TipoBersaglio | ""; id: number | null; nome: string }

export interface Fascia { nome: string; da: number }
export interface Scala {
  id: number; nome: string | null; bersaglio: BersaglioScala;
  tipo_organizzazione: { id: number; nome: string | null; flag: string[] } | null; portata: number; fasce: Fascia[];
}
export interface RigaReputazione {
  /** l'id della riga (stringa, come la scheda di sempre) */
  id: string; bersaglio: BersaglioNome; valore: number; portata: number; fascia: string;
}
export interface EventoReputazione {
  id: number; bersaglio: BersaglioNome; delta: number; valore: number; motivo: string;
  origine: "master" | "missione" | "innesco" | string; partecipazione_id: number | null; creato_at: string; ora: number | null;
}
export interface InnescoReputazione {
  id: number; pg: { id: number; nome: string }; bersaglio: BersaglioNome; delta: number; testo: string;
  prossima_ora: number; ogni_s: number | null; attivo: boolean; scattato: number; secondi_rimasti: number | null;
}
export interface InnescoCorpo { delta?: number; prossima_ora?: number; ogni_s?: number | null; testo?: string; attivo?: boolean }

export const reputazioneApi = {
  scale: () => request<Scala[]>("GET", `${R}/scale`),
  creaScala: (b: { nome: string; bersaglio: BersaglioScala; tipo_organizzazione_id?: number | null; portata: number; fasce: Fascia[] }) =>
    request<Scala>("POST", `${R}/scale`, b),
  modificaScala: (id: number, b: { portata?: number; fasce?: Fascia[] }) => request<Scala>("PATCH", `${R}/scale/${enc(id)}`, b),
  delPg: (pg: number) => request<RigaReputazione[]>("GET", `${R}/pg/${enc(pg)}`),
  /** D335: `delta` oppure `valore`, uno solo */
  rettifica: (pg: number, b: { bersaglio: Bersaglio; delta?: number; valore?: number; motivo: string }) =>
    request<{ riga: RigaReputazione; reputazione: RigaReputazione[] }>("POST", `${R}/pg/${enc(pg)}`, b),
  togli: (pg: number, rid: string, motivo: string) =>
    request<{ reputazione: RigaReputazione[] }>("DELETE", `${R}/pg/${enc(pg)}/${enc(rid)}?motivo=${enc(motivo)}`),
  storia: (pg: number) => request<EventoReputazione[]>("GET", `${R}/pg/${enc(pg)}/storia`),
  inneschi: () => request<{ ora_gioco: number; inneschi: InnescoReputazione[]; avvisi: InnescoReputazione[] }>("GET", `${R}/inneschi`),
  creaInnesco: (b: { pg_id: number; bersaglio: Bersaglio; delta: number; prossima_ora: number; ogni_s?: number | null; testo?: string }) =>
    request<InnescoReputazione>("POST", `${R}/inneschi`, b),
  modificaInnesco: (id: number, b: InnescoCorpo) => request<InnescoReputazione>("PATCH", `${R}/inneschi/${enc(id)}`, b),
  registra: (id: number) => request<{ riga: RigaReputazione; innesco: InnescoReputazione }>("POST", `${R}/inneschi/${enc(id)}/registra`),
};
