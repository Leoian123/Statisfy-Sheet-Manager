// La reputazione per il Master (D333–D336, `/api/reputazione`): scale e fasce per tipo di bersaglio, le righe di un
// PG con la rettifica, la rimozione e la storia. Gli inneschi di reputazione sono gli inneschi unici (api/inneschi.ts, D358). Il bersaglio è sempre
// {tipo, id}: un PNG, un dio (l'id della sua voce) o un'organizzazione. La fascia la calcola il server dal valore.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

const enc = encodeURIComponent;
const R = "/reputazione";

export type TipoBersaglio = Risposte["TipoBersaglio"];
export type BersaglioScala = Risposte["BersaglioScala"];
export interface Bersaglio { tipo: TipoBersaglio; id: number }
export type BersaglioNome = Risposte["BersaglioNome"];
export type Fascia = Risposte["Fascia"];
export type Scala = Risposte["Scala"];
export type RigaReputazione = Risposte["RigaReputazione"];
export type EventoReputazione = Risposte["EventoReputazione"];

export const reputazioneApi = {
  scale: () => request<Scala[]>("GET", `${R}/scale`),
  creaScala: (b: { nome: string; bersaglio: BersaglioScala; tipo_organizzazione_id?: number | null; portata: number; fasce: Fascia[] }) =>
    request<Scala>("POST", `${R}/scale`, b),
  modificaScala: (id: number, b: { portata?: number; fasce?: Fascia[] }) => request<Scala>("PATCH", `${R}/scale/${enc(id)}`, b),
  delPg: (pg: number) => request<RigaReputazione[]>("GET", `${R}/pg/${enc(pg)}`),
  /** D335: `delta` oppure `valore`, uno solo */
  rettifica: (pg: number, b: { bersaglio: Bersaglio; delta?: number; valore?: number; motivo: string }) =>
    request<Risposte["ReputazionePgNuovoEsito"]>("POST", `${R}/pg/${enc(pg)}`, b),
  togli: (pg: number, rid: string, motivo: string) =>
    request<Risposte["ReputazionePgToltoEsito"]>("DELETE", `${R}/pg/${enc(pg)}/${enc(rid)}?motivo=${enc(motivo)}`),
  storia: (pg: number) => request<EventoReputazione[]>("GET", `${R}/pg/${enc(pg)}/storia`),
};
