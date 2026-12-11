// Il tempo fuori dagli scontri (/api/tempo, solo Master): chi, per quanto e facendo cosa. Le regole di rigenerazione
// stanno nei dati delle risorse e le applica solo il server.
import type { TipoPortatore } from "../lib/portatori";
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type Contesto = Risposte["Contesto"];
export type TempoEsito = Risposte["TempoAvanzaNuovoEsito"];

export type PortatoreTempo = Risposte["PortatoreTempo"];

export const tempoApi = {
  /** `riposo` = il contesto del «Riposo del gruppo» e la durata proposta, in secondi (vuoto se non ce n'è uno) */
  /** `portatori_proposti` = chi la scelta propone (D125: i membri del gruppo, anche PNG e creature), modificabili;
   *  `proposti` = i soli PG fra loro */
  contesti: () => request<Risposte["TempoContestiEsito"]>("GET", "/tempo/contesti"),
  /** `altri` = PNG ed esemplari di creature per cui passa lo stesso tempo (D15, D29) */
  /** `muoveOrologio` (D268): falso = il tempo passa solo per i portatori scelti, l'orologio della campagna resta */
  avanza: (charIds: number[], secondi: number, contestoId: number, altri: { tipo: TipoPortatore; id: number }[] = [], muoveOrologio = true) =>
    request<Risposte["TempoAvanzaNuovoEsito"]>("POST", "/tempo/avanza", { char_ids: charIds, ...(altri.length ? { portatori: altri } : {}), secondi,
      contesto_id: contestoId, ...(muoveOrologio ? {} : { muove_orologio: false }) }),
};
